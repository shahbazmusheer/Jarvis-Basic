"""Tracks what the assistant is saying, so the microphone can ignore its own voice."""
import threading
from collections import deque

from core.commandText import has_wake_word


class SpeechState:
    def __init__(self):
        self._lock = threading.Lock()
        self._count = 0
        self._recent = deque(maxlen=20)  # (number, text, interruptible)
        self._active = None

    def begin(self, text, interruptible):
        with self._lock:
            self._count += 1
            self._active = (self._count, text, interruptible)
            self._recent.append(self._active)

    def end(self):
        with self._lock:
            self._active = None

    def is_muted(self):
        """True while speaking something that cannot be interrupted by voice."""
        with self._lock:
            return self._active is not None and not self._active[2]

    def snapshot(self):
        """Call before listening. Includes whatever is being spoken right now."""
        with self._lock:
            return self._active[0] - 1 if self._active else self._count

    def spoken_since(self, snapshot):
        with self._lock:
            return [(text, ok) for number, text, ok in self._recent if number > snapshot]


def should_forward(heard, writing_mode, spoken):
    """Decide whether recognised text should reach the command processor.

    `spoken` lists what the assistant said while this audio was recorded. In that
    case the audio may be our own voice, so only a "stop" request is accepted.
    """
    heard = heard.lower()
    if spoken:
        return (
            all(interruptible for _, interruptible in spoken)
            and has_wake_word(heard)
            and "stop" in heard.split()
            and not any("stop" in text.lower() for text, _ in spoken)
        )
    return writing_mode or has_wake_word(heard)
