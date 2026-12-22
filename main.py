import os
import sys
import threading
from queue import Queue

from dotenv import load_dotenv

# Load .env (next to the .exe when packaged) before importing the app modules.
_app_dir = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
load_dotenv(os.path.join(_app_dir, ".env"))

if "--download-models" in sys.argv:
    from tools.download_models import main as download_models

    download_models(*sys.argv[sys.argv.index("--download-models") + 1:][:1])
    sys.exit()

from core import settings
from core.speechEngine import VOICES
from core.speechState import SpeechState
from workers.processorWorker import processorWorker
from workers.ttsWorker import ttsWorker
from workers.micWorker import micWorker
from ui.appUi import appUi
from commands.commandRouter import get_memory

if __name__ == "__main__":
    text_queue = Queue()
    response_queue = Queue()

    def preview(profile):
        response_queue.put({"text": f"Hello, I am {profile.name}.", "speaker": profile.id,
                            "profile": profile, "micAccess": False})

    ui = appUi(voices=VOICES, on_preview=preview)

    speech_state = SpeechState()  # What the assistant is currently saying
    stop_event = threading.Event()  # Event to signal threads to stop
    interrupt_event = threading.Event()  # Event to signal interruption

    current = settings.get()
    for profile in current.profiles:
        if profile.greeting:
            response_queue.put({
                "text": profile.greeting.replace("{user}", current.user_name),
                "speaker": profile.id, "micAccess": False,
            })

    # Daemon threads exit when the main program does.
    mic_thread = threading.Thread(target=micWorker, args=(text_queue, stop_event, speech_state, ui), daemon=True)
    process_thread = threading.Thread(target=processorWorker, args=(text_queue, response_queue, stop_event, interrupt_event, ui), daemon=True)
    tts_thread = threading.Thread(target=ttsWorker, args=(response_queue, stop_event, interrupt_event, speech_state, ui), daemon=True)

    tts_thread.start()
    process_thread.start()
    mic_thread.start()
    threading.Thread(target=get_memory, daemon=True).start()  # load the memory model early

    ui.run()  # Start the UI (this will block until the UI is closed)

    # Tell all threads to stop, and wait briefly for them
    stop_event.set()
    interrupt_event.set()
    mic_thread.join(timeout=1)
    process_thread.join(timeout=1)
    tts_thread.join(timeout=1)
