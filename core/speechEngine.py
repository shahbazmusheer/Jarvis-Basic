import time

import pyttsx3
import speech_recognition as sr

from core.config import (
    dynamic_energy_threshold, energy_threshold, non_speaking_duration,
    pause_threshold, phrase_threshold,
)

recognizer = sr.Recognizer()
recognizer.energy_threshold = energy_threshold
recognizer.pause_threshold = pause_threshold
recognizer.phrase_threshold = phrase_threshold
recognizer.dynamic_energy_threshold = dynamic_energy_threshold
recognizer.non_speaking_duration = non_speaking_duration

engine = pyttsx3.init('sapi5')  # the voices installed in Windows; works offline
VOICES = [(v.id, v.name) for v in engine.getProperty('voices')]


def speak(text, interrupt_event, profile, position=0):
    """Say `text` with the profile's voice. `position` picks a voice for "Automatic"."""
    try:
        engine.stop()  # clear previous speech

        ids = [voice_id for voice_id, _ in VOICES]
        if ids:
            voice = profile.voice if profile.voice in ids else ids[position % len(ids)]
            engine.setProperty('voice', voice)
        engine.setProperty('rate', profile.rate)
        engine.setProperty('volume', profile.volume)

        engine.say(text)

        # Non-blocking speech loop
        engine.startLoop(False)
        try:
            while engine.isBusy():
                if interrupt_event.is_set():
                    engine.stop()   # interrupt immediately
                    break
                engine.iterate()
                time.sleep(0.01)   # prevents CPU spike
        finally:
            engine.endLoop()  # otherwise every later startLoop() fails

    except Exception as e:
        print(f"Speech failed: {e!r}")
