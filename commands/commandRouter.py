import re
import threading
import time

from commands.commandHandlers import (
    handle_close, handle_news, handle_open, handle_play,
    OFFLINE_MESSAGE, handle_search, handle_system, handle_time, say,
)
from core import brain, live, settings
from core.commandText import normalize, strip_fillers
from core.memory import MemoryStore, default_embedder, default_path
from data.socialData import get_social_response

# Commands that start with a verb and take an argument.
ARGUMENT_COMMANDS = (
    (re.compile(r"open(?: (.+))?"), handle_open),
    (re.compile(r"close(?: (.+))?"), handle_close),
    (re.compile(r"play(?: (.+))?"), handle_play),
    (re.compile(r"search(?: for)?(?: (.+))?"), handle_search),
)

# Commands that must match the whole phrase.
_TARGET = r"(?: (?:the |my )?(?:computer|pc|system|laptop))?"
POWER_COMMANDS = (
    ("sleep", re.compile(rf"(?:go to )?sleep{_TARGET}")),
    ("restart", re.compile(rf"restart{_TARGET}")),
    ("shutdown", re.compile(rf"(?:shutdown|shut down){_TARGET}")),
    ("hibernate", re.compile(rf"hibernate{_TARGET}")),
    ("lock", re.compile(r"lock(?: (?:the |my )?(?:computer|pc|system|laptop|screen))?")),
)
NEWS = re.compile(
    r"(?:what's |what is )?(?:(?:tell|read|show|get|give)(?: me)? )?(?:the )?"
    r"(?:(?:latest|today's|tech|technology) )*news(?: headlines)?"
)
TIME = re.compile(
    r"what time is it(?: now)?|"
    r"(?:(?:what is|what's|tell me) )?(?:the )?(?:current )?time(?: now)?"
)

WEATHER = re.compile(
    r"(?:(?:what's|what is|how is|how's|tell me) )?(?:the )?weather(?: like)?"
    r"(?: today| now)?(?: in (.+?))?(?: today| now)?"
)
REMEMBER = re.compile(r"remember(?: that)? (.+)")
RECALL = re.compile(r"(?:what do you remember about|do you remember|recall) (.+)")
ABOUT_ME = re.compile(r"what do you (?:remember|know) about me")
FORGET_LAST = re.compile(r"forget (?:that|the last (?:thing|one|memory))")
FORGET_ALL = re.compile(
    r"forget everything|(?:clear|erase|delete|wipe) (?:your|my|the|all) memor(?:y|ies)"
)

WHO = re.compile(r"who are you|what is your name|what's your name")

NEEDS_CONFIRMATION = {"sleep", "restart", "shutdown", "hibernate"}
CONFIRM_SECONDS = 30
_CONFIRM = re.compile(r"(?:yes[ ,]*)?confirm|yes")
_CANCEL = re.compile(r"no|cancel")

_pending = None  # (action, expiry time)
_memory = None
_memory_lock = threading.Lock()


def cancel_pending():
    global _pending
    _pending = None


def get_memory():
    """Open the memory on first use. Returns None if disabled or broken."""
    global _memory
    with _memory_lock:
        if not settings.get().memory_enabled:
            return None
        if _memory is None:
            try:
                _memory = MemoryStore(default_path(), default_embedder())
            except Exception as e:
                print(f"Memory unavailable: {e!r}")
        return _memory


def _record(text, reply="", kind="chat"):
    memory = get_memory()
    if memory:
        try:
            memory.add(kind, text, reply)
            return True
        except Exception as e:
            print(f"Could not save memory: {e!r}")
    return False


def _ask_to_confirm(action, what, speaker, response_queue):
    global _pending
    _pending = (action, time.monotonic() + CONFIRM_SECONDS)
    wake = settings.get().profile(speaker).wake_words[0].title()
    say(response_queue, f"Say {wake}, confirm, to {what}.", speaker)


def _memory_command(text, speaker, response_queue):
    """Handle remember, recall and forget. Returns False for anything else."""
    remember = REMEMBER.fullmatch(text)
    recall = RECALL.fullmatch(text)
    about_me = ABOUT_ME.fullmatch(text)
    forget_last = FORGET_LAST.fullmatch(text)
    forget_all = FORGET_ALL.fullmatch(text)
    if not (remember or recall or about_me or forget_last or forget_all):
        return False

    memory = get_memory()
    if not memory:
        say(response_queue, "My memory is switched off or unavailable.", speaker)
    elif remember:
        saved = _record(remember.group(1), kind="fact")
        say(response_queue, "I'll remember that." if saved else "I couldn't save that.", speaker)
    elif forget_all:
        _ask_to_confirm("forget", "erase all my memories", speaker, response_queue)
    elif forget_last:
        forgot = memory.forget_last()
        say(response_queue, "Forgotten." if forgot else "There is nothing to forget.", speaker)
    else:
        if about_me:
            found = memory.recent(5, kind="fact")
        else:
            found = memory.search(recall.group(1), 3, kind="fact") or memory.search(recall.group(1), 3)
        if not found:
            say(response_queue, "I don't remember anything about that.", speaker)
        for item in found:
            prefix = "You told me" if item.kind == "fact" else "You once said"
            say(response_queue, f"{prefix}: {item.text}", speaker, interruptible=True)
    return True


def _in_character(line, name):
    """The canned lines were written for Jarvis and Alexa; rename them for others."""
    if name.lower() in ("jarvis", "alexa"):
        return line
    return re.sub(r"\b(?:Jarvis and Alexa|Jarvis|Alexa)\b", lambda _: name, line)


def routeCommand(command, speaker, response_queue):
    """Route a command that has already had its wake word removed."""
    global _pending
    spoken = normalize(command)
    text = strip_fillers(spoken)

    pending, _pending = _pending, None  # any new command clears a pending action
    if pending:
        if time.monotonic() > pending[1]:
            if _CONFIRM.fullmatch(text):
                say(response_queue, "That request expired. Please ask again.", speaker)
                return
        elif _CONFIRM.fullmatch(text):
            if pending[0] != "forget":
                handle_system(pending[0], speaker, response_queue)
            elif get_memory():
                get_memory().forget_all()
                say(response_queue, "My memory is now empty.", speaker)
            return
        elif _CANCEL.fullmatch(text):
            say(response_queue, "Cancelled.", speaker)
            return

    for action, pattern in POWER_COMMANDS:
        if pattern.fullmatch(text):
            if action in NEEDS_CONFIRMATION:
                _ask_to_confirm(action, f"{action} the computer", speaker, response_queue)
            else:
                handle_system(action, speaker, response_queue)
            return

    if _memory_command(text, speaker, response_queue):
        return

    for pattern, handler in ARGUMENT_COMMANDS:
        match = pattern.fullmatch(text)
        if match:
            handler(match.group(1) or "", speaker, response_queue)
            _record(text)
            return

    if NEWS.fullmatch(text):
        handle_news(speaker, response_queue)
        return
    if TIME.fullmatch(text):
        handle_time(speaker, response_queue)
        return

    weather = WEATHER.fullmatch(text)
    if weather:
        current = settings.get()
        report = (live.weather(weather.group(1) or current.city)
                  if current.online_info else OFFLINE_MESSAGE)
        say(response_queue, report, speaker, interruptible=True)
        return

    if not spoken:
        say(response_queue, "Yes, boss?", speaker)
        return

    current = settings.get()
    profile = current.profile(speaker)
    if WHO.fullmatch(text):
        say(response_queue, f"I am {profile.name}.", speaker, interruptible=True)
        return

    # With a real model available, canned lines only answer short, direct phrases.
    canned = get_social_response(spoken, strict=brain.available())
    if canned:
        say(response_queue, _in_character(canned, profile.name), speaker, interruptible=True)
        return

    memory = get_memory()
    answer = brain.ask(spoken, memory, profile)
    if answer:
        _record(spoken, answer)
    elif memory and (facts := memory.search(spoken, 1, kind="fact")):
        answer = f"You told me: {facts[0].text}"
    say(response_queue,
        answer or f"I'm sorry {current.user_name}, I don't know how to help with that yet.",
        speaker, interruptible=True)
