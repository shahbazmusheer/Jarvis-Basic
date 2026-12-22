"""Free, key-less sources of current information."""
import json
import urllib.request
import xml.etree.ElementTree as ET
from urllib.parse import urlencode

TIMEOUT = 6


def _get(url, params):
    request = urllib.request.Request(f"{url}?{urlencode(params)}", headers={"User-Agent": "Jarvis"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return response.read()


def headlines(query, limit=6):
    """Recent Google News headlines about `query`, or [] on any failure."""
    try:
        data = _get("https://news.google.com/rss/search",
                    {"q": query, "hl": "en-PK", "gl": "PK", "ceid": "PK:en"})
        return [
            f"{item.findtext('title', '')} ({item.findtext('pubDate', '')})"
            for item in ET.fromstring(data).findall("./channel/item")[:limit]
        ]
    except Exception as e:
        print(f"Headline search failed: {type(e).__name__}")
        return []


def weather(city=""):
    """One spoken sentence about the current weather, from Open-Meteo."""
    if not city:
        return "Tell me a city, or add your city in settings."
    try:
        places = json.loads(_get("https://geocoding-api.open-meteo.com/v1/search",
                                 {"name": city, "count": 1})).get("results")
        if not places:
            return f"I couldn't find a city called {city}."
        now = json.loads(_get("https://api.open-meteo.com/v1/forecast", {
            "latitude": places[0]["latitude"],
            "longitude": places[0]["longitude"],
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
        }))["current"]
        return (f"In {places[0]['name']} it is {round(now['temperature_2m'])} degrees Celsius, "
                f"humidity {round(now['relative_humidity_2m'])} percent, "
                f"wind {round(now['wind_speed_10m'])} kilometres per hour.")
    except Exception as e:
        print(f"Weather request failed: {type(e).__name__}")
        return "I couldn't fetch the weather."
