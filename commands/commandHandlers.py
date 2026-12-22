import webbrowser
import subprocess
import os
import requests
import pyautogui # Required for typing
from datetime import datetime
from data.musicData import songs
from data.appData import apps

def handle_open(command, isAlexa, response_queue):
    original_name = command.replace("open", "").strip().lower()
    lookup_name = original_name.replace(" ", "")
    
    if original_name == "":
        response_queue.put({"text": "What should I open?", "isAlexa": isAlexa, "micAccess": False})
        return

    if lookup_name in apps:
        open_cmd = apps[lookup_name]["open"]
        response_queue.put({"text": f"Opening {original_name}", "isAlexa": isAlexa, "micAccess": False})
        try:
            subprocess.Popen(f"start {open_cmd}", shell=True)
        except Exception:
            webbrowser.open(f"https://www.{lookup_name}.com")
        return
    
    webbrowser.open(f"https://www.{lookup_name}.com")

def handle_close(command, isAlexa, response_queue):
    original_name = command.replace("close", "").strip().lower()
    lookup_name = original_name.replace(" ", "")

    if lookup_name in apps:
        process_name = apps[lookup_name]["close"]
        response_queue.put({"text": f"Closing {original_name}", "isAlexa": isAlexa, "micAccess": False})
        subprocess.Popen(["taskkill", "/F", "/IM", process_name], shell=True)
    else:
        response_queue.put({"text": f"I couldn't find {original_name} in my list.", "isAlexa": isAlexa, "micAccess": False})

def handle_play(command, isAlexa, response_queue):
    original_name = command.replace("play", "").strip().lower()
    lookup_name = original_name.replace(" ", "")

    if lookup_name in songs:
        response_queue.put({"text": f"Playing {original_name}", "isAlexa": isAlexa, "micAccess": False})
        webbrowser.open(songs[lookup_name])
    else:
        response_queue.put({"text": f"Searching for {original_name} on YouTube", "isAlexa": isAlexa, "micAccess": False})
        webbrowser.open(f"https://www.youtube.com/results?search_query={original_name}")

def handle_system(command, isAlexa, response_queue):
    if "sleep" in command:
        response_queue.put({"text": "Sleeping the computer", "isAlexa": isAlexa, "micAccess": False})
        subprocess.Popen(["powershell","-Command","Start-Sleep -Milliseconds 300; rundll32.exe powrprof.dll,SetSuspendState 0,1,0"])
    elif "restart" in command:
        response_queue.put({"text": "Restarting the computer", "isAlexa": isAlexa, "micAccess": False})
        subprocess.Popen(["powershell","-Command","Restart-Computer -Force"])
    elif "shutdown" in command:
        response_queue.put({"text": "Shutting down the computer", "isAlexa": isAlexa, "micAccess": False})
        subprocess.Popen(["powershell","-Command","Stop-Computer -Force"])
    elif "hibernate" in command:
        response_queue.put({"text": "Hibernating the computer", "isAlexa": isAlexa, "micAccess": False})
        subprocess.Popen(["powershell","-Command","shutdown /h"])
    elif "lock" in command:
        response_queue.put({"text": "Locking the computer", "isAlexa": isAlexa, "micAccess": False})
        subprocess.Popen(["powershell","-Command","rundll32.exe user32.dll,LockWorkStation"])

def handle_news(command, isAlexa, response_queue):
    api_key = os.getenv("NEWS_API_KEY")
    if not api_key:
        response_queue.put({"text": "API key not configured.", "isAlexa": isAlexa, "micAccess": False})
        return
    try:
        res = requests.get(f"https://newsdata.io/api/1/latest?apikey={api_key}&q=technology", timeout=5)
        if res.status_code == 200:
            data = res.json()
            if data.get("status") == "success":
                for article in data.get("results", [])[:5]:
                    response_queue.put({"text": article["title"], "isAlexa": isAlexa, "micAccess":True})
    except:
        response_queue.put({"text": "Failed to fetch news.", "isAlexa": isAlexa, "micAccess": False})

def handle_search(command, isAlexa, response_queue):
    query = command.replace("search", "").strip()
    if query =="":
        response_queue.put({"text": "Please specify what to search for.", "isAlexa": isAlexa,"micAccess": False})
        return
    response_queue.put({"text": f"Searching for {query}", "isAlexa": isAlexa,"micAccess": False})
    webbrowser.open(f"https://www.google.com/search?q={query}")

def handle_time(command, isAlexa, response_queue):
    now = datetime.now().strftime("%H:%M:%S")
    response_queue.put({"text": f"The current time is {now}", "isAlexa": isAlexa,"micAccess": False})

# --- NEW WRITING LOGIC ---
def handle_write(text, isAlexa, response_queue):
    """Types the provided text using the keyboard."""
    if text.strip():
        # Adds a space after each phrase for natural writing
        pyautogui.typewrite(text + " ")