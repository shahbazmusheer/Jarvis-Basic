import json
import os
import tempfile
import unittest
from unittest.mock import patch

from core import commandText, settings, stt
from tests.test_routing import Base, drain
from ui.theme import blend
from workers import processorWorker


def with_friday():
    current = settings.Settings()
    current.profiles.append(settings.Profile("f", "Friday", ["friday", "hey computer"]))
    return current


class SettingsTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict(os.environ, {"JARVIS_HOME": folder.name})
        env.start()
        self.addCleanup(env.stop)
        self.path = os.path.join(folder.name, "settings.json")
        settings._current = None
        self.addCleanup(settings.use, settings.Settings())

    def test_defaults_are_offline(self):
        current = settings.get()
        self.assertEqual([p.name for p in current.profiles], ["Jarvis", "Alexa"])
        self.assertFalse(current.online_speech or current.use_gemini or current.online_info)

    def test_save_and_reload_updates_wake_words(self):
        settings.save(with_friday())
        settings._current = None
        self.assertEqual(settings.get().profiles[2].name, "Friday")
        self.assertTrue(commandText.has_wake_word("hey computer, open chrome"))
        self.assertEqual(commandText.strip_wake_words("Hey Computer open chrome"), "open chrome")

    def test_invalid_settings_are_not_saved(self):
        for change in ({"wake_words": ["jarvis"]}, {"wake_words": ["stop"]},
                       {"wake_words": []}, {"wake_words": ["r2d2"]}, {"name": "alexa"},
                       {"accent": "red"}, {"rate": 9000}, {"avatar": "/no/such/file"}):
            with self.subTest(change):
                current = with_friday()
                vars(current.profiles[2]).update(change)
                with self.assertRaises(ValueError):
                    settings.save(current)
        self.assertFalse(os.path.exists(self.path))

    def test_broken_file_is_kept_and_defaults_used(self):
        with open(self.path, "w") as file:
            file.write("{not json")
        self.assertEqual(len(settings.get().profiles), 2)
        self.assertTrue(os.path.exists(self.path + ".bad"))

    def test_missing_avatar_keeps_profiles(self):
        current = with_friday()
        current.profiles[2].avatar = self.path + ".png"
        with open(self.path, "w") as file:
            json.dump({"profiles": [vars(p) for p in current.profiles], "future_option": 1}, file)
        self.assertEqual(settings.get().profiles[2].avatar, "")

    def test_first_wake_word_picks_the_profile(self):
        current = with_friday()
        settings.use(current)
        self.assertEqual(current.speaker_for("friday what did alexa say"), "f")
        self.assertEqual(current.speaker_for("alexa who is friday"), "alexa")
        self.assertIsNone(current.speaker_for("hello"))


class CustomProfileTests(Base):
    def setUp(self):
        super().setUp()
        settings.use(with_friday())
        self.addCleanup(settings.use, settings.Settings())

    def say(self, command):
        processorWorker.processCommand(command, self.responses, unittest.mock.Mock(),
                                       unittest.mock.Mock())
        return drain(self.responses)

    def test_custom_profile_answers_as_itself(self):
        reply = self.say("Friday who are you")[0]
        self.assertEqual((reply["text"], reply["speaker"]), ("I am Friday.", "f"))

    def test_confirmation_names_its_wake_word(self):
        self.assertIn("Say Friday, confirm", self.say("friday shutdown")[0]["text"])
        self.popen.assert_not_called()
        self.say("friday confirm")
        self.popen.assert_called_once()

    def test_canned_lines_are_renamed(self):
        self.assertNotIn("Jarvis", commandRouterLine("I'm Jarvis. We are Jarvis and Alexa."))


def commandRouterLine(line):
    from commands.commandRouter import _in_character

    return _in_character(line, "Friday")


class SpeechToTextTests(unittest.TestCase):
    def test_offline_never_calls_google(self):
        settings.use(settings.Settings(speech_model="/no/such/model"))
        recognizer = unittest.mock.Mock()
        with self.assertRaisesRegex(RuntimeError, "download-models"):
            stt.transcribe(unittest.mock.Mock(), recognizer)
        recognizer.recognize_google.assert_not_called()
        settings.use(settings.Settings())

    def test_blend(self):
        self.assertEqual(blend("#ffffff", "#000000", 0.5), "#808080")


if __name__ == "__main__":
    unittest.main()
