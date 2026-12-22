import os
import subprocess
import time
import webbrowser
from datetime import datetime
from urllib.parse import quote_plus

from core import settings
from data.appData import apps
from data.musicData import songs


OFFLINE_MESSAGE = "Online information is switched off. You can turn it on in settings."


def say(response_queue, text, speaker, interruptible=False):
    """Queue a spoken reply. `interruptible` keeps the mic open for "stop"."""
    response_queue.put({"text": text, "speaker": speaker, "micAccess": interruptible})


def _google(query):
    webbrowser.open(f"https://www.google.com/search?q={quote_plus(query)}")


def handle_open(name, speaker, response_queue):
    if not name:
        say(response_queue, "What should I open?", speaker)
        return

    app = apps.get(name.replace(" ", ""))
    if not app:
        # Never guess a domain from speech: it could belong to anyone.
        say(response_queue, f"I don't know {name}. Searching for it.", speaker)
        _google(name)
        return

    say(response_queue, f"Opening {name}", speaker)
    # The target comes from our own list, never from speech.
    target = os.path.expandvars(app["open"])
    subprocess.Popen(f'start "" "{target}"', shell=True)


def handle_close(name, speaker, response_queue):
    app = apps.get(name.replace(" ", ""))
    if not app:
        say(response_queue, f"I couldn't find {name or 'that'} in my list.", speaker)
        return

    process_name = app["close"]
    if process_name.lower() == "explorer.exe":
        # Killing explorer.exe would remove the taskbar, so close its windows only.
        args = ["powershell", "-NoProfile", "-Command",
                "(New-Object -ComObject Shell.Application).Windows() | ForEach-Object { $_.Quit() }"]
    else:
        # No /F: the app gets a chance to ask about unsaved work.
        args = ["taskkill", "/IM", process_name]

    try:
        closed = subprocess.run(args, capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        closed = False
    say(response_queue, f"Closing {name}" if closed else f"I couldn't close {name}.", speaker)


def handle_play(name, speaker, response_queue):
    if not name:
        say(response_queue, "What should I play?", speaker)
        return

    url = songs.get(name.replace(" ", ""))
    if url:
        say(response_queue, f"Playing {name}", speaker)
        webbrowser.open(url)
    else:
        say(response_queue, f"Searching for {name} on YouTube", speaker)
        webbrowser.open(f"https://www.youtube.com/results?search_query={quote_plus(name)}")


def handle_search(query, speaker, response_queue):
    if not query:
        say(response_queue, "Please specify what to search for.", speaker)
        return
    say(response_queue, f"Searching for {query}", speaker)
    _google(query)


POWER_ACTIONS = {
    "sleep": ("Sleeping the computer",
              "Start-Sleep -Milliseconds 300; rundll32.exe powrprof.dll,SetSuspendState 0,1,0"),
    "restart": ("Restarting the computer", "Restart-Computer -Force"),
    "shutdown": ("Shutting down the computer", "Stop-Computer -Force"),
    "hibernate": ("Hibernating the computer", "shutdown /h"),
    "lock": ("Locking the computer", "rundll32.exe user32.dll,LockWorkStation"),
}


def handle_system(action, speaker, response_queue):
    message, script = POWER_ACTIONS[action]
    say(response_queue, message, speaker)
    subprocess.Popen(["powershell", "-NoProfile", "-Command", script])


def handle_news(speaker, response_queue):
    if not settings.get().online_info:
        say(response_queue, OFFLINE_MESSAGE, speaker)
        return
    api_key = os.getenv("NEWS_API_KEY")
    if not api_key:
        say(response_queue, "API key not configured.", speaker)
        return
    try:
        import requests

        res = requests.get("https://newsdata.io/api/1/latest",
                           params={"apikey": api_key, "q": "technology"}, timeout=5)
        res.raise_for_status()
        data = res.json()
        if data.get("status") != "success":
            raise ValueError("unsuccessful response")
        titles = [a["title"] for a in data.get("results", [])[:5] if a.get("title")]
    except Exception as e:
        # Log the type only: the message can contain the URL with the API key.
        print(f"News request failed: {type(e).__name__}")
        say(response_queue, "Failed to fetch news.", speaker)
        return

    if not titles:
        say(response_queue, "I found no news right now.", speaker)
    for title in titles:
        say(response_queue, title, speaker, interruptible=True)


def handle_time(speaker, response_queue):
    now = datetime.now().strftime("%H:%M")
    say(response_queue, f"The current time is {now}", speaker)


def handle_write(text, speaker, response_queue):
    """Types the dictated text into the focused window."""
    if not text.strip():
        return
    import pyautogui  # imported lazily: needs a desktop session

    text += " "
    if text.isascii():
        pyautogui.typewrite(text)
        return

    # typewrite() silently drops non-ASCII characters, so paste instead.
    import pyperclip

    previous = pyperclip.paste()
    pyperclip.copy(text)
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.2)  # let the target app read the clipboard before restoring it
    pyperclip.copy(previous)
