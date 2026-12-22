# workers/micWorker.py
import speech_recognition as sr
from core.speechEngine import recognizer
import core.config as config # Import the config

def micWorker(text_queue, stop_event, mic_stop_event, ui):
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.1)
        
        while not stop_event.is_set():
            if mic_stop_event.is_set():
                continue
            try:
                ui.update_status("🎙️ Listening...") 
                audio = recognizer.listen(source, timeout=10, phrase_time_limit=8)
                
                ui.update_status("⚙️ Recognizing...")
                text = recognizer.recognize_google(audio, language="en-IN").lower()
                
                # --- MODIFIED LOGIC ---
                # If writing mode is ON, put EVERYTHING in the queue
                # If writing mode is OFF, only put it if wake words are present
                if config.WRITING_MODE or any(w in text for w in ["jarvis", "alexa", "help", "use"]):
                    isAlexa = "alexa" in text
                    ui.update_heard(text, isAlexa)
                    text_queue.put(text)
                
            except sr.WaitTimeoutError:
                continue
            except sr.UnknownValueError:
                continue
            except Exception as e:
                ui.update_status(" Error:- " + str(e))