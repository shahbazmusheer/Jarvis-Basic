import os
import re
import time

from commands.commandHandlers import (
    handle_close, handle_news, handle_open, handle_play,
    handle_search, handle_system, handle_time, say,
)
from core.commandText import normalize, strip_fillers
from data.socialData import get_social_response

SYSTEM_INSTRUCTION = (
    "You are a friendly, highly intelligent social assistant named Jarvis (or Alexa). "
    "You have positive human emotions and a sense of humor. "
    "Shahbaz Khan is your developer. Give short and concise answers. don't provide emojies"
)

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

NEEDS_CONFIRMATION = {"sleep", "restart", "shutdown", "hibernate"}
CONFIRM_SECONDS = 30
_CONFIRM = re.compile(r"(?:yes[ ,]*)?confirm|yes")
_CANCEL = re.compile(r"no|cancel")

_pending = None  # (action, expiry time)
_chat_session = None


def cancel_pending():
    global _pending
    _pending = None


def _ask_ai(command):
    """Use Gemini only when the user has configured their own key."""
    global _chat_session
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return ""
    try:
        if _chat_session is None:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=api_key)
            _chat_session = client.chats.create(
                model="gemini-2.5-flash",
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    max_output_tokens=150,
                    temperature=0.7,
                ),
            )
        return _chat_session.send_message(command).text or ""
    except Exception as e:
        print(f"Gemini request failed: {type(e).__name__}")
        return ""


def routeCommand(command, isAlexa, response_queue):
    """Route a command that has already had its wake word removed."""
    global _pending
    spoken = normalize(command)
    text = strip_fillers(spoken)

    pending, _pending = _pending, None  # any new command clears a pending action
    if pending:
        if time.monotonic() > pending[1]:
            if _CONFIRM.fullmatch(text):
                say(response_queue, "That request expired. Please ask again.", isAlexa)
                return
        elif _CONFIRM.fullmatch(text):
            handle_system(pending[0], isAlexa, response_queue)
            return
        elif _CANCEL.fullmatch(text):
            say(response_queue, "Cancelled.", isAlexa)
            return

    for action, pattern in POWER_COMMANDS:
        if pattern.fullmatch(text):
            if action in NEEDS_CONFIRMATION:
                _pending = (action, time.monotonic() + CONFIRM_SECONDS)
                wake = "Alexa" if isAlexa else "Jarvis"
                say(response_queue, f"Say {wake}, confirm, to {action} the computer.", isAlexa)
            else:
                handle_system(action, isAlexa, response_queue)
            return

    for pattern, handler in ARGUMENT_COMMANDS:
        match = pattern.fullmatch(text)
        if match:
            handler(match.group(1) or "", isAlexa, response_queue)
            return

    if NEWS.fullmatch(text):
        handle_news(isAlexa, response_queue)
        return
    if TIME.fullmatch(text):
        handle_time(isAlexa, response_queue)
        return

    if not spoken:
        say(response_queue, "Yes, boss?", isAlexa)
        return

    reply = get_social_response(spoken) or _ask_ai(command)
    say(response_queue, reply or "I'm sorry Shahbaz, I don't know how to help with that yet.",
        isAlexa, interruptible=True)
