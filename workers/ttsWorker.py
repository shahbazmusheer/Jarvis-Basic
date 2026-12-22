import queue

from core import settings
from core.speechEngine import speak


def ttsWorker(response_queue, stop_event, interrupt_event, speech_state, ui):
    while not stop_event.is_set():
        try:
            response = response_queue.get(timeout=0.5)
        except queue.Empty:
            continue
        text = response["text"]
        current = settings.get()
        # "profile" is set when previewing a voice that is not saved yet.
        profile = response.get("profile") or current.profile(response["speaker"])
        position = next((i for i, p in enumerate(current.profiles) if p.id == profile.id), 0)

        ui.update_status("🎤 Speaking...")
        ui.add_ai_response(text, profile)

        interrupt_event.clear()
        speech_state.begin(text, response["micAccess"])
        try:
            speak(text, interrupt_event, profile, position)
        finally:
            speech_state.end()
            response_queue.task_done()

        if response.get("exit"):
            ui.exit()
            return
