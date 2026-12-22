import os
import queue
import unittest
from unittest.mock import MagicMock, patch

import core.config as config
from commands import commandHandlers, commandRouter
from core import settings
from core.memory import HashEmbedder, MemoryStore
from data import socialData
from workers import processorWorker


def drain(q):
    items = []
    while not q.empty():
        items.append(q.get_nowait())
    return items


class Base(unittest.TestCase):
    """Replaces everything that touches the real computer."""

    def setUp(self):
        self.popen = self._patch(commandHandlers.subprocess, "Popen")
        self.run_ = self._patch(commandHandlers.subprocess, "run")
        self.run_.return_value.returncode = 0
        self.browser = self._patch(commandHandlers.webbrowser, "open")
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        commandRouter.cancel_pending()
        settings.use(settings.Settings())
        commandRouter._memory = MemoryStore(":memory:", HashEmbedder())
        self.addCleanup(setattr, commandRouter, "_memory", None)
        config.WRITING_MODE = False
        self.responses = queue.Queue()

    def _patch(self, target, name):
        patcher = patch.object(target, name)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def route(self, command):
        commandRouter.routeCommand(command, "jarvis", self.responses)
        return [r["text"] for r in drain(self.responses)]


class RoutingTests(Base):
    def test_ordinary_speech_does_not_run_power_actions(self):
        for phrase in ("what is the clock", "do not shutdown", "how do i restart my router",
                       "tell me how to lock a door", "i sleep late"):
            with self.subTest(phrase):
                self.route(phrase)
                self.assertNotIn("yes", self.route("yes"))
                self.popen.assert_not_called()

    def test_power_actions_need_confirmation(self):
        for phrase in ("shutdown", "shut down the computer", "restart", "go to sleep", "hibernate"):
            with self.subTest(phrase):
                self.popen.reset_mock()
                self.assertIn("confirm", self.route(phrase)[0])
                self.popen.assert_not_called()
                self.route("confirm")
                self.popen.assert_called_once()

    def test_cancel_other_command_or_expiry_drops_pending_action(self):
        for between in ("cancel", "what time is it"):
            self.route("shutdown")
            self.route(between)
            self.route("confirm")
        with patch.object(commandRouter.time, "monotonic", side_effect=[0, 1000]):
            self.route("shutdown")
            self.assertIn("expired", self.route("confirm")[0])
        self.popen.assert_not_called()

    def test_lock_is_immediate(self):
        self.route("lock the computer")
        self.popen.assert_called_once()

    def test_search_keeps_query_and_encodes_it(self):
        self.route("search research papers")
        self.browser.assert_called_with("https://www.google.com/search?q=research+papers")
        self.route("search c# & c++")
        self.browser.assert_called_with("https://www.google.com/search?q=c%23+%26+c%2B%2B")

    def test_search_wins_over_words_inside_query(self):
        self.route("search how to close a file")
        self.run_.assert_not_called()
        self.browser.assert_called_once()

    def test_unknown_app_is_searched_not_guessed(self):
        self.route("open totallyunknown")
        self.browser.assert_called_once_with("https://www.google.com/search?q=totallyunknown")

    def test_close_is_not_forced(self):
        self.route("close notepad")
        self.assertEqual(self.run_.call_args.args[0], ["taskkill", "/IM", "notepad.exe"])

    def test_close_explorer_does_not_kill_shell(self):
        self.route("close file explorer")
        self.assertNotIn("taskkill", self.run_.call_args.args[0])

    def test_close_failure_is_reported(self):
        self.run_.return_value.returncode = 1
        self.assertIn("couldn't close", self.route("close notepad")[0])

    def test_time_and_polite_prefix(self):
        self.assertIn("current time", self.route("can you what time is it")[0])
        self.assertIn("current time", self.route("what is the time please")[0])

    def test_news_is_off_by_default(self):
        self.assertIn("switched off", self.route("news")[0])

    def test_news_without_key(self):
        settings.use(settings.Settings(online_info=True))
        self.assertEqual(self.route("tell me the latest news"), ["API key not configured."])


class SocialTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(socialData.random, "choice", side_effect=lambda pool: pool)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_feelings(self):
        for phrase in ("i am not good", "i am not happy", "i'm unwell", "i am feeling down"):
            self.assertIs(socialData.get_social_response(phrase), socialData.POOL_IAM_SAD, phrase)
        self.assertIs(socialData.get_social_response("i am very good"), socialData.POOL_IAM_GOOD)
        self.assertIs(socialData.get_social_response("i am feeling tired"), socialData.POOL_IAM_TIRED)

    def test_only_whole_words_match(self):
        for phrase in ("what is this", "which city", "that was great"):
            self.assertIsNone(socialData.get_social_response(phrase), phrase)
        self.assertIs(socialData.get_social_response("hi"), socialData.POOL_GREETINGS)


class ProcessorTests(Base):
    def setUp(self):
        super().setUp()
        self.write = self._patch(processorWorker, "handle_write")
        self.interrupt = MagicMock()
        self.ui = MagicMock()

    def say(self, command):
        return processorWorker.processCommand(command, self.responses, self.interrupt, self.ui)

    def test_writing_mode_keeps_dictation_unchanged(self):
        self.say("Jarvis start writing")
        self.say("Jarvis is typing a Letter to Alexa")
        self.assertTrue(config.WRITING_MODE)
        self.assertEqual(self.write.call_args.args[0], "Jarvis is typing a Letter to Alexa")
        self.say("Jarvis stop writing")
        self.assertFalse(config.WRITING_MODE)

    def test_writing_word_does_not_type_outside_writing_mode(self):
        self.say("jarvis what are you writing")
        self.write.assert_not_called()

    def test_stop_clears_queued_replies(self):
        self.responses.put({"text": "headline"})
        self.say("jarvis stop")
        self.assertTrue(self.responses.empty())
        self.interrupt.set.assert_called_once()

    def test_exit_queues_goodbye_and_lets_tts_close(self):
        self.assertFalse(self.say("jarvis goodbye"))
        self.assertTrue(drain(self.responses)[0]["exit"])
        self.ui.exit.assert_not_called()

    def test_leave_inside_sentence_does_not_exit(self):
        self.assertTrue(self.say("jarvis search annual leave policy"))


if __name__ == "__main__":
    unittest.main()
