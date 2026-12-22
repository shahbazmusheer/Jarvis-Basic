import speech_recognition as sr

import core.config as config
from core import settings, stt
from core.speechEngine import recognizer
from core.speechState import should_forward


def micWorker(text_queue, stop_event, speech_state, ui):
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.1)

        while not stop_event.is_set():
            if speech_state.is_muted():
                stop_event.wait(0.1)  # don't spin while the assistant talks
                continue
            try:
                ui.update_status("🎙️ Listening...")
                snapshot = speech_state.snapshot()
                # A short timeout keeps the "was it speaking?" window small.
                audio = recognizer.listen(source, timeout=2, phrase_time_limit=8)
                spoken = speech_state.spoken_since(snapshot)
                if not all(interruptible for _, interruptible in spoken):
                    continue

                ui.update_status("⚙️ Recognizing...")
                text = stt.transcribe(audio, recognizer)

                if text and should_forward(text, config.WRITING_MODE, spoken):
                    current = settings.get()
                    ui.update_heard(text, current.profile(current.speaker_for(text)))
                    text_queue.put(text)

            except (sr.WaitTimeoutError, sr.UnknownValueError):
                continue
            except Exception as e:
                ui.update_status(" Error:- " + str(e))
                stop_event.wait(3)
