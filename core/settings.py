"""Assistant profiles and app options, stored in one local JSON file."""
import copy
import json
import os
import re
import threading
import uuid
from dataclasses import asdict, dataclass, field, fields

from core import commandText

# Words that already mean something, so they cannot wake a profile.
RESERVED = frozenset(
    "a the yes no confirm cancel stop open close play search exit quit leave goodbye lock sleep "
    "restart shutdown hibernate news time weather remember forget please hey ok okay".split()
)
_COLOR = re.compile(r"#[0-9a-fA-F]{6}")
_WAKE = re.compile(r"[a-z]+(?:[ '][a-z]+)*")


@dataclass
class Profile:
    id: str
    name: str
    wake_words: list
    voice: str = ""  # installed voice id; "" picks one automatically
    rate: int = 140
    volume: float = 1.0
    accent: str = "#00FFFF"
    background: str = "#000000"
    text_color: str = "#FFFFFF"
    avatar: str = ""  # image path; "" uses the built-in picture or the initial
    greeting: str = ""  # spoken at start-up; {user} is replaced with your name
    personality: str = ""  # extra instructions for the AI model


def default_profiles():
    return [
        Profile("jarvis", "Jarvis", ["jarvis"],
                greeting="Welcome back, {user}. I am standing by and ready when you are, Boss.",
                personality="Calm, precise and dryly witty."),
        Profile("alexa", "Alexa", ["alexa"], accent="#BB86FC",
                greeting="Primary interface stabilized. Alexa reporting in.",
                personality="Warm, upbeat and encouraging."),
    ]


@dataclass
class Settings:
    profiles: list = field(default_factory=default_profiles)
    user_name: str = "Shahbaz"
    city: str = ""
    # Everything online is off until you switch it on.
    online_speech: bool = False  # Google speech recognition instead of Vosk
    use_gemini: bool = False  # needs GEMINI_API_KEY in .env
    online_info: bool = False  # news, weather and web search for answers
    ollama_model: str = ""  # local AI model, e.g. "qwen2.5:1.5b"
    memory_enabled: bool = True
    speech_model: str = ""  # Vosk model folder; "" uses the downloaded one

    def profile(self, profile_id):
        """The profile with this id, or the first one if it was deleted."""
        return next((p for p in self.profiles if p.id == profile_id), self.profiles[0])

    def speaker_for(self, heard):
        """Id of the profile whose wake word comes first in `heard`, or None."""
        text = heard.lower()
        found = []
        for profile in self.profiles:
            for word in profile.wake_words:
                match = re.search(rf"\b{re.escape(word)}\b", text)
                if match:
                    found.append((match.start(), -len(word), profile.id))
        return min(found)[2] if found else None


def new_profile(number):
    return Profile(uuid.uuid4().hex[:8], f"Assistant {number}", [], accent="#00FF88")


def validate(settings):
    """Return a list of problems, in words a user can act on."""
    problems, names, words = [], set(), {}
    if not settings.profiles:
        return ["Keep at least one profile."]
    for p in settings.profiles:
        label = p.name.strip() or "(unnamed)"
        if not p.name.strip():
            problems.append("Every profile needs a name.")
        elif p.name.strip().lower() in names:
            problems.append(f"Two profiles are called {label}.")
        names.add(p.name.strip().lower())
        if not p.wake_words:
            problems.append(f"{label}: add at least one wake word.")
        for word in p.wake_words:
            if not _WAKE.fullmatch(word) or len(word) < 2:
                problems.append(f"{label}: wake word '{word}' may only use letters a-z and spaces.")
            elif word in RESERVED:
                problems.append(f"{label}: '{word}' is already a command word.")
            elif words.setdefault(word, p.id) != p.id:
                problems.append(f"{label}: wake word '{word}' is used by another profile.")
        for what, value in (("accent", p.accent), ("background", p.background),
                            ("text", p.text_color)):
            if not _COLOR.fullmatch(value):
                problems.append(f"{label}: {what} colour must look like #00FFFF.")
        if not 80 <= p.rate <= 250:
            problems.append(f"{label}: speed must be between 80 and 250.")
        if not 0 <= p.volume <= 1:
            problems.append(f"{label}: volume must be between 0 and 1.")
        if p.avatar and not os.path.isfile(p.avatar):
            problems.append(f"{label}: the avatar file does not exist.")
    return problems


def data_dir():
    base = os.getenv("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.getenv("JARVIS_HOME") or os.path.join(base, "Jarvis")


def _known(cls, data):
    names = {f.name for f in fields(cls)}
    return {k: v for k, v in data.items() if k in names}


def _from_dict(data):
    values = _known(Settings, data)
    values["profiles"] = [Profile(**_known(Profile, p)) for p in data["profiles"]]
    settings = Settings(**values)
    # A missing avatar is not worth discarding every profile for.
    for p in settings.profiles:
        if p.avatar and not os.path.isfile(p.avatar):
            p.avatar = ""
    problems = validate(settings)
    if problems:
        raise ValueError(problems[0])
    return settings


_lock = threading.Lock()
_current = None


def _path():
    return os.path.join(data_dir(), "settings.json")


def _apply(settings):
    global _current
    _current = settings
    commandText.set_wake_words([w for p in settings.profiles for w in p.wake_words])


def get():
    """The current settings. Treat the result as read-only; use save() to change it."""
    with _lock:
        if _current is None:
            settings = Settings()
            try:
                with open(_path(), encoding="utf-8") as file:
                    settings = _from_dict(json.load(file))
            except FileNotFoundError:
                pass
            except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
                print(f"Settings could not be read ({e}); using defaults.")
                try:
                    os.replace(_path(), _path() + ".bad")  # keep it for the user to fix
                except OSError:
                    pass
            _apply(settings)
        return _current


def save(settings):
    """Validate, write to disk and start using `settings`. Raises ValueError."""
    settings = copy.deepcopy(settings)
    problems = validate(settings)
    if problems:
        raise ValueError("\n".join(problems))
    with _lock:
        os.makedirs(data_dir(), exist_ok=True)
        temporary = _path() + ".tmp"
        with open(temporary, "w", encoding="utf-8") as file:
            json.dump(asdict(settings), file, indent=2)
        os.replace(temporary, _path())  # never leaves a half-written file
        _apply(settings)


def use(settings):
    """Use `settings` without writing them (tests)."""
    with _lock:
        _apply(settings)
