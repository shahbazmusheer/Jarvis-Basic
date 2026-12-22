"""One-time download of the free offline models. After this, no internet is needed.

    python main.py --download-models            (US English speech model, ~40 MB)
    python main.py --download-models en-in      (Indian English speech model, ~36 MB)
"""
import os
import tempfile
import urllib.request
import zipfile

from core import settings, stt

VOSK_URL = "https://alphacephei.com/vosk/models/{}.zip"


def download_speech_model(language):
    name = stt.VOSK_MODELS[language]
    root = os.path.join(settings.data_dir(), "models")
    if os.path.isdir(os.path.join(root, name)):
        print(f"Speech model already installed: {name}")
        return
    os.makedirs(root, exist_ok=True)
    print(f"Downloading {name}...")
    with tempfile.TemporaryDirectory(dir=root) as temporary:
        archive = os.path.join(temporary, "model.zip")
        urllib.request.urlretrieve(VOSK_URL.format(name), archive)
        with zipfile.ZipFile(archive) as files:
            files.extractall(temporary)
        # Moved into place only when complete.
        os.replace(os.path.join(temporary, name), os.path.join(root, name))


def main(language="en-us"):
    if language not in stt.VOSK_MODELS:
        raise SystemExit(f"Choose one of: {', '.join(stt.VOSK_MODELS)}")
    download_speech_model(language)
    print("Downloading the memory model (~70 MB)...")
    from core.memory import FastEmbedder

    FastEmbedder(download=True)
    print("Done. Jarvis can now run offline.")
