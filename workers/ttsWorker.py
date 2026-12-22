import queue

from core.speechEngine import speak


def ttsWorker(response_queue, stop_event, interrupt_event, speech_state, ui):
    while not stop_event.is_set():
        try:
            response = response_queue.get(timeout=0.5)
        except queue.Empty:
            continue
        text = response["text"]
        isAlexa = response["isAlexa"]

        ui.update_status("🎤 Speaking...")
        ui.add_ai_response(text, isAlexa)

        interrupt_event.clear()
        speech_state.begin(text, response["micAccess"])
        try:
            speak(text, interrupt_event, isAlexa)
        finally:
            speech_state.end()
            response_queue.task_done()

        if response.get("exit"):
            ui.exit()
            return
