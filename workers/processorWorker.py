import queue

import core.config as config
from commands.commandHandlers import handle_write, say
from commands.commandRouter import cancel_pending, routeCommand
from core import commandText, settings


def _clear(response_queue):
    """Drop replies that have not been spoken yet."""
    while True:
        try:
            response_queue.get_nowait()
        except queue.Empty:
            return
        response_queue.task_done()


def processCommand(command, response_queue, interrupt_event, ui):
    """Handle one recognised phrase. Returns False when the app should exit."""
    lowered = commandText.normalize(command)
    current = settings.get()
    speaker = current.profile(current.speaker_for(lowered)).id

    if config.WRITING_MODE:
        if commandText.has_wake_word(lowered) and commandText.matches(commandText.STOP_WRITING, lowered):
            config.WRITING_MODE = False
            ui.update_status("✅ Normal Mode")
            say(response_queue, "Leaving writing mode, boss. Back to normal.", speaker)
        else:
            ui.update_status("✍️ Writing...")
            handle_write(command, speaker, response_queue)  # keep the dictation as heard
        return True

    if not commandText.has_wake_word(lowered):
        return True

    if commandText.matches(commandText.START_WRITING, lowered):
        cancel_pending()
        config.WRITING_MODE = True
        ui.update_status("📝 Writing Mode")
        say(response_queue, "Writing mode enabled. I will type everything you say.", speaker)
    elif commandText.matches(commandText.STOP, lowered):
        cancel_pending()
        _clear(response_queue)
        interrupt_event.set()
    elif commandText.matches(commandText.EXIT, lowered):
        cancel_pending()
        _clear(response_queue)
        interrupt_event.set()
        # The TTS worker closes the window after it has said this.
        response_queue.put({"text": "Goodbye Boss!", "speaker": speaker,
                            "micAccess": False, "exit": True})
        return False
    else:
        routeCommand(commandText.strip_wake_words(lowered), speaker, response_queue)
    return True


def processorWorker(text_queue, response_queue, stop_event, interrupt_event, ui):
    running = True
    while running and not stop_event.is_set():
        try:
            command = text_queue.get(timeout=0.5)
        except queue.Empty:
            continue
        try:
            running = processCommand(command, response_queue, interrupt_event, ui)
        except Exception as e:
            print(f"Command failed: {e!r}")
            ui.update_status("Command failed")
        finally:
            text_queue.task_done()
