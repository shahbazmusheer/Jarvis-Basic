import unittest

from core.speechState import SpeechState, should_forward


class SpeechStateTests(unittest.TestCase):
    def test_wake_word_needed_unless_writing(self):
        self.assertFalse(should_forward("open chrome", False, []))
        self.assertTrue(should_forward("jarvis open chrome", False, []))
        self.assertTrue(should_forward("dear sir", True, []))

    def test_own_voice_is_ignored(self):
        spoken = [("Some headline", True)]
        self.assertFalse(should_forward("some headline", True, spoken))
        self.assertFalse(should_forward("jarvis open chrome", False, spoken))
        self.assertTrue(should_forward("jarvis stop", False, spoken))
        self.assertFalse(should_forward("jarvis stop", False, [("Stop press: news", True)]))
        self.assertFalse(should_forward("jarvis stop", False, [("Writing mode enabled", False)]))

    def test_tracks_speech_during_a_listen(self):
        state = SpeechState()
        before = state.snapshot()
        state.begin("hello", False)
        self.assertTrue(state.is_muted())
        during = state.snapshot()
        state.end()
        self.assertEqual(state.spoken_since(before), [("hello", False)])
        self.assertEqual(state.spoken_since(during), [("hello", False)])
        self.assertEqual(state.spoken_since(state.snapshot()), [])


if __name__ == "__main__":
    unittest.main()
