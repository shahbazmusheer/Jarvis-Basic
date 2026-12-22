import io
import os
import tempfile
import time
import unittest
from unittest.mock import patch

from commands import commandRouter
from core import brain, live, settings
from core.memory import HashEmbedder, MemoryStore
from tests.test_routing import Base


class MemoryStoreTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "sub", "memory.db")

    def open(self, embedder=None):
        store = MemoryStore(self.path, embedder or HashEmbedder())
        self.addCleanup(store._db.close)
        return store

    def test_persists_and_finds_related_memory(self):
        self.open().add("fact", "my sister's name is ayesha")
        store = self.open()
        store.add("chat", "open chrome")
        self.assertEqual(store.search("sister name")[0].text, "my sister's name is ayesha")
        self.assertEqual(store.search("quantum physics"), [])

    def test_recent_between_and_forget(self):
        store = self.open()
        store.add("chat", "old", created=100)
        store.add("chat", "new", created=time.time())
        self.assertEqual([m.text for m in store.recent(2)], ["old", "new"])
        self.assertEqual([m.text for m in store.between(0, 200)], ["old"])
        self.assertEqual(store.forget_last(), 1)
        self.assertEqual(store.forget_all(), 1)
        self.assertEqual(store.recent(), [])

    def test_reindexes_when_the_model_changes(self):
        self.open().add("fact", "i like green tea")
        other = HashEmbedder()
        other.name = "another"
        self.assertTrue(self.open(other).search("green tea"))


class MemoryCommandTests(Base):
    def gemini(self):
        settings.use(settings.Settings(use_gemini=True))
        return patch.dict(os.environ, {"GEMINI_API_KEY": "test"})

    def test_remember_recall_and_about_me(self):
        self.route("remember that my car is a white corolla")
        self.assertIn("white corolla", self.route("what do you remember about my car")[0])
        self.assertIn("white corolla", self.route("what do you know about me")[0])
        self.assertIn("white corolla", self.route("what colour is my car")[0])

    def test_forget_everything_needs_confirmation(self):
        self.route("remember that i like tea")
        self.route("forget everything")
        self.assertTrue(commandRouter._memory.recent())
        self.route("confirm")
        self.assertFalse(commandRouter._memory.recent())
        self.popen.assert_not_called()

    def test_answer_uses_memory_and_is_saved(self):
        self.route("remember that my car is a white corolla")
        with self.gemini(), \
                patch.object(brain, "_gemini", return_value="**A Corolla.**") as model:
            self.assertEqual(self.route("which car do i drive"), ["A Corolla."])
        self.assertIn("white corolla", model.call_args.args[1])
        self.assertEqual(commandRouter._memory.recent()[-1].reply, "A Corolla.")

    def test_long_question_is_not_hijacked_by_canned_lines(self):
        with self.gemini(), \
                patch.object(brain, "_gemini", return_value="From the model") as model:
            self.assertEqual(self.route("how do student loans work in germany"), ["From the model"])
            model.assert_called_once()

    def test_weather_is_off_by_default(self):
        with patch.object(live, "weather") as weather:
            self.assertIn("switched off", self.route("what's the weather")[0])
        weather.assert_not_called()

    def test_weather(self):
        settings.use(settings.Settings(online_info=True))
        with patch.object(live, "weather", return_value="Sunny") as weather:
            self.assertEqual(self.route("what's the weather like in lahore today"), ["Sunny"])
        weather.assert_called_with("lahore")


class BrainTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        settings.use(settings.Settings())

    def test_no_model_configured(self):
        self.assertEqual(brain.ask("hello there"), "")

    def test_falls_back_to_ollama(self):
        os.environ.update(GEMINI_API_KEY="x")
        settings.use(settings.Settings(use_gemini=True, ollama_model="m"))
        with patch.object(brain, "_gemini", side_effect=OSError), \
                patch.object(brain, "_ollama", return_value="local answer"):
            self.assertEqual(brain.ask("hello there"), "local answer")

    def test_api_key_alone_does_not_go_online(self):
        os.environ["GEMINI_API_KEY"] = "x"
        with patch.object(brain, "_gemini") as cloud, patch.object(live, "headlines") as news:
            self.assertEqual(brain.ask("latest cricket score"), "")
            self.assertEqual(brain._with_headlines("latest cricket score", "q"), "q")
        cloud.assert_not_called()
        news.assert_not_called()

    def test_headlines_only_for_current_questions(self):
        settings.use(settings.Settings(online_info=True))
        with patch.object(live, "headlines", return_value=["Big story"]) as search:
            self.assertIn("Big story", brain._with_headlines("latest cricket score", "q"))
            self.assertEqual(brain._with_headlines("what is a prime number", "q"), "q")
        search.assert_called_once()

    def test_parses_news_feed(self):
        feed = (b"<rss><channel><item><title>T</title><pubDate>D</pubDate></item>"
                b"</channel></rss>")
        with patch.object(live.urllib.request, "urlopen", return_value=io.BytesIO(feed)):
            self.assertEqual(live.headlines("x"), ["T (D)"])


if __name__ == "__main__":
    unittest.main()
