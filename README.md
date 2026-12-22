# Jarvis Basic

A Windows voice assistant with editable personas. It runs **offline and free by
default**. Jarvis and Alexa are included, and you can add your own.

## Setup (Windows)

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py --download-models    # once, needs internet (about 110 MB)
python main.py
```

For Indian English speech use `python main.py --download-models en-in` (install
only one speech model, or choose its folder in settings). Compare it with the
default `en-us` using your own voice.

## Requirements

Designed for an Intel i5 (5th generation) with 8 GB RAM, 64-bit Windows, 64-bit
Python and a microphone. No graphics card is needed.

## Profiles

Press the gear button to add, edit or delete profiles. Each has its own name,
wake words, voice, speed, volume, colours, picture, start-up greeting and
personality (used by AI answers). Start a command with a profile's wake word and
that profile answers. Changes apply when you press Save.

- **Voices** are the ones installed in Windows. Add more in Windows Settings under
  Time & language > Speech. Some newer voices are not visible to this kind of app.
- **Wake words** must be words the offline speech model knows. The app warns you
  if one is not.

## Offline and online

| Works offline | Needs internet |
| --- | --- |
| Speech recognition (Vosk), voices, memory | `open` for websites, `play`, `search` |
| Apps, power actions, time, writing mode | News, weather, Google speech, Gemini |
| AI answers through Ollama (optional) | |

Online services are switched off until you enable them in settings (General tab).
For them, also run `pip install -r requirements-online.txt` and copy
`.env.example` to `.env` for keys.

- News needs a free `NEWS_API_KEY`. Weather needs no key (Open-Meteo).
- Gemini needs a key. With billing enabled it can also use Google Search, and
  Google charges beyond its monthly free allowance. On the free tier, Google
  News headlines are used instead.

### Local AI (optional)

Without an AI model, Jarvis handles commands, memory and built-in replies only.
For free conversation, install [Ollama](https://ollama.com), run
`ollama pull qwen2.5:1.5b`, and enter `qwen2.5:1.5b` in settings. Expect slow
replies on an old i5, and no knowledge of recent events.

## Commands

Start each command with a wake word, such as "Jarvis" or "Alexa".

| Say | Effect |
| --- | --- |
| `open <app>` / `close <app>` | Apps listed in `data/appData.py` |
| `play <song>` | A song from `data/musicData.py`, or a YouTube search |
| `search <query>` | Google search |
| `what time is it`, `who are you` | Current time, the profile's name |
| `news`, `weather in <city>` | Online only |
| `lock` | Locks the computer |
| `sleep`, `restart`, `shutdown`, `hibernate` | Asks first: reply "Jarvis, confirm" (or "cancel") within 30 seconds |
| `start writing` / `stop writing` | Dictate into the focused window |
| `stop` | Stops speaking |
| `exit` | Closes the assistant |

While the assistant is talking, only "stop" is accepted, and only during news
headlines and conversational replies.

`close` asks apps to close normally, so an app with unsaved work may stay open.

## Memory

Conversations, commands such as `open` and `search`, and things you ask it to
remember are saved in `%LOCALAPPDATA%\Jarvis\memory.db`, shared by all profiles. With the
downloaded memory model they are found by meaning; without it, only similar
words match. Dictation in writing mode is never saved.

| Say | Effect |
| --- | --- |
| `remember that <fact>` | Saves a fact |
| `what do you remember about <topic>` | Reads matching memories |
| `what do you know about me` | Reads your latest facts |
| `forget that` | Deletes the newest memory |
| `forget everything` | Deletes all, after "Jarvis, confirm" |

## Privacy

With the default settings, audio, memories and questions stay on this computer.
(`play` and `search` still open your browser.)

- **Google speech on:** everything the microphone picks up while listening is sent
  to Google, before the wake word is checked.
- **Gemini on:** questions are sent with recent and related memories. Google may
  use free-tier content to improve its products.
- **Online information on:** time-sensitive questions may go to Google News, and
  weather cities to Open-Meteo.

The memory file is not encrypted: do not ask it to remember passwords.

## Tests

```
python -m unittest discover -v
```

No microphone, Windows, network or third-party packages are needed.

## Building the .exe

```powershell
pip install -r requirements-build.txt
pyinstaller jarvis.spec
```

The result is `dist\JARVIS.exe`. Run `JARVIS.exe --download-models` once. Put any `.env` next to it, and publish builds
through GitHub Releases instead of committing them. Never put API keys in the
source code: they end up inside the executable.
