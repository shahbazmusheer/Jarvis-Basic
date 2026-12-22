# Jarvis Basic

A Windows voice assistant with two personas, Jarvis and Alexa.

## Setup (Windows)

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # optional API keys
python main.py
```

A microphone and an internet connection are required.

## Privacy

Everything the microphone picks up while listening is sent to Google speech
recognition, **before** the wake word is checked. With `GEMINI_API_KEY` set,
questions the assistant cannot answer itself are also sent to Gemini.

## Commands

Start each command with "Jarvis" or "Alexa".

| Say | Effect |
| --- | --- |
| `open <app>` / `close <app>` | Apps listed in `data/appData.py` |
| `play <song>` | A song from `data/musicData.py`, or a YouTube search |
| `search <query>` | Google search |
| `news`, `what time is it` | Headlines, current time |
| `lock` | Locks the computer |
| `sleep`, `restart`, `shutdown`, `hibernate` | Asks first: reply "Jarvis, confirm" (or "cancel") within 30 seconds |
| `start writing` / `stop writing` | Dictate into the focused window |
| `stop` | Stops speaking |
| `exit` | Closes the assistant |

While the assistant is talking, only "stop" is accepted, and only during news
headlines and conversational replies.

`close` asks apps to close normally, so an app with unsaved work may stay open.

## Tests

```
python -m unittest discover -v
```

No microphone, Windows or third-party packages are needed.

## Building the .exe

```powershell
pip install -r requirements-build.txt
pyinstaller jarvis.spec
```

The result is `dist\JARVIS.exe`. Put your `.env` next to it, and publish builds
through GitHub Releases instead of committing them. Never put API keys in the
source code: they end up inside the executable.
