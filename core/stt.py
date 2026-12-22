"""Speech to text. Offline with Vosk unless the user chooses Google."""
import json
import os
import threading

from core import settings

VOSK_MODELS = {"en-us": "vosk-model-small-en-us-0.15", "en-in": "vosk-model-small-en-in-0.4"}
_lock = threading.Lock()
_loaded = (None, None)  # (folder, model)


def model_dir():
    chosen = settings.get().speech_model
    if chosen:
        return chosen
    root = os.path.join(settings.data_dir(), "models")
    for name in VOSK_MODELS.values():
        if os.path.isdir(os.path.join(root, name)):
            return os.path.join(root, name)
    return os.path.join(root, VOSK_MODELS["en-us"])


def _model():
    global _loaded
    folder = model_dir()
    with _lock:
        if _loaded[0] != folder:
            if not os.path.isdir(folder):
                raise RuntimeError("Speech model missing. Run: python main.py --download-models")
            import vosk

            vosk.SetLogLevel(-1)
            _loaded = (folder, vosk.Model(folder))
        return _loaded[1]


def unknown_words(wake_words):
    """Wake words the offline model can never hear. Empty if it can't be checked."""
    try:
        model = _model()
    except Exception:
        return []
    return [w for w in wake_words
            if any(model.vosk_model_find_word(part) < 0 for part in w.split())]


def transcribe(audio, recognizer):
    """Text for a SpeechRecognition AudioData, or "" if nothing was understood."""
    if settings.get().online_speech:
        return recognizer.recognize_google(audio, language="en-IN")
    model = _model()
    import vosk

    decoder = vosk.KaldiRecognizer(model, 16000)
    decoder.AcceptWaveform(audio.get_raw_data(convert_rate=16000, convert_width=2))
    return json.loads(decoder.FinalResult()).get("text", "")
