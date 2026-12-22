import os
import time
from google import genai
from google.genai import types
from commands.commandHandlers import *
from data.socialData import get_social_response

# 1. Setup Client
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or "AIzaSyAepOiSL_rMLKOQiM8VXz5zOodlQboKQss" 
client = genai.Client(api_key=GEMINI_API_KEY)

SYSTEM_INSTRUCTION = (
    "You are a friendly, highly intelligent social assistant named Jarvis (or Alexa). "
    "You have positive human emotions and a sense of humor. "
    "Shahbaz Khan is your developer. Give short and concise answers. don't provide emojies"
)

chat_session = client.chats.create(
    model="gemini-2.5-flash",
    config=types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        max_output_tokens=150,
        temperature=0.7 
    )
)

commandRouter = {
    "open": handle_open,
    "close": handle_close,
    "play": handle_play,
    "sleep": handle_system,
    "restart": handle_system,
    "shutdown": handle_system,
    "lock": handle_system,
    "news": handle_news,
    "search": handle_search,
    "time": handle_time,
    "writing": handle_write, # Added writing
    "typing": handle_write   # Added typing
}

def routeCommand(command, isAlexa, response_queue):
    command_lower = command.lower()

    for keyword, handler in commandRouter.items():
        if keyword in command_lower:
            handler(command, isAlexa, response_queue)
            return
        
    offline_talk = get_social_response(command_lower)
    if offline_talk:
        response_queue.put({"text": offline_talk, "isAlexa": isAlexa, "micAccess": True})
        return

    ai_response_text = ""
    # for attempt in range(1):
    #     try:
    #         response = chat_session.send_message(command)
    #         ai_response_text = response.text
    #         break 
    #     except Exception:
    #         time.sleep(2)
    #         continue
    
    if not ai_response_text:
        ai_response_text = "I'm sorry Shahbaz, I couldn't heard that, properly."

    response_queue.put({"text": ai_response_text, "isAlexa": isAlexa, "micAccess": True})