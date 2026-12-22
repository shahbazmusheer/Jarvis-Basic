"""Pure text helpers shared by the workers and the router (no hardware imports)."""
import re

_FILLER_RE = re.compile(r"^(?:(?:hey|ok|okay|please|can you|could you|would you)\b[ ,]*)+")

START_WRITING = re.compile(r"(?:(?:start|enable) (?:writing|typing)|startwriting|starttyping)(?: mode)?")
STOP_WRITING = re.compile(r"stop(?: (?:writing|typing)(?: mode)?)?")
EXIT = re.compile(r"(?:exit|quit|leave|goodbye)(?: (?:the )?(?:app|application|program))?")
STOP = re.compile(r"stop(?: (?:talking|speaking|it|now))?")


def normalize(text):
    """Lowercase, unify apostrophes, collapse spaces and trim punctuation."""
    text = text.lower().replace("\u2019", "'")
    return " ".join(text.split()).strip(" ,.?!")


def set_wake_words(words):
    """Called when profiles change. Longer phrases are matched first."""
    global _WAKE_RE
    ordered = sorted(set(words), key=len, reverse=True)
    _WAKE_RE = re.compile(rf"\b(?:{'|'.join(map(re.escape, ordered))})\b")


_WAKE_RE = None
set_wake_words(["jarvis", "alexa"])


def has_wake_word(text):
    return bool(_WAKE_RE.search(text.lower()))


def strip_wake_words(text):
    return normalize(_WAKE_RE.sub("", normalize(text)))


def strip_fillers(text):
    """Remove polite lead-ins so that the command verb comes first."""
    text = _FILLER_RE.sub("", text)
    return re.sub(r"[ ,]*\bplease$", "", text).strip()


def matches(pattern, text):
    """True if the whole command (ignoring wake words and fillers) matches."""
    return bool(pattern.fullmatch(strip_fillers(strip_wake_words(text))))
