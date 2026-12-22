# workers/processorWorker.py
import queue
import os
import core.config as config # Import the config
from commands.commandRouter import routeCommand
from commands.commandHandlers import handle_write

def processorWorker(text_queue, response_queue, stop_event, interrupt_event, ui):
    while True:
        try:
            command = text_queue.get(timeout=0.5)
        except queue.Empty:
            if stop_event.is_set():
                break
            continue
        
        os.system("cls")
        command_lower = command.lower().strip()

        # --- 1. HANDLE WRITING MODE LOGIC ---
        if config.WRITING_MODE:
            # CHECK FOR STOP: Must use wake word to stop
            if any(w in command_lower for w in ["jarvis", "alexa"]) and \
               ("stop" in command_lower or "typing" in command_lower or "writing" in command_lower):
                
                config.WRITING_MODE = False # Reset global config
                ui.update_status("✅ Normal Mode")
                response_queue.put({
                    "text": "Stopping writing mode, boss. Back to normal.",
                    "isAlexa": "alexa" in command_lower,
                    "micAccess": True
                })
            else:
                # TYPING: No wake word needed here
                ui.update_status("✍️ Writing...")
                # Remove wake words if user accidentally says them
                clean_text = command_lower.replace("jarvis", "").replace("alexa", "").strip()
                handle_write(clean_text, False, response_queue)
            
            text_queue.task_done()
            continue

        # --- 2. STANDARD MODE ---
        isAlexa = "alexa" in command_lower
        isJarvis = "jarvis" in command_lower
        
        if not (isAlexa or isJarvis):
            text_queue.task_done()
            continue

        command_cleaned = command_lower.replace("alexa", "").replace("jarvis", "").strip()
        
        # --- 3. CHECK FOR START WRITING ---
        if "startwriting" in command_cleaned.replace(" ", "") or \
           "starttyping" in command_cleaned.replace(" ", "") or \
           "startwriting" in command_cleaned:
            
            config.WRITING_MODE = True # Set global config
            ui.update_status("📝 Writing Mode")
            response_queue.put({
                "text": "Writing mode enabled. I will type everything you say.",
                "isAlexa": isAlexa,
                "micAccess": True
            })
            text_queue.task_done()
            continue

        # --- 4. HANDLE STOP/EXIT/ROUTING ---
        if "stop" in command_cleaned:
            interrupt_event.set()
            text_queue.task_done()
            continue
        
        if any(word in command_cleaned for word in ["exit", "quit", "leave", "goodbye"]):
            interrupt_event.set()
            response_queue.put({"text": "Goodbye Boss!", "isAlexa": isAlexa, "micAccess": False})
            stop_event.set()
            ui.exit()
            return

        routeCommand(command_cleaned, isAlexa, response_queue)
        text_queue.task_done()