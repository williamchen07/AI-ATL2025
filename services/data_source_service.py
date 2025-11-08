# services/data_source_service.py
from typing import List, Dict
import requests
import os
from dotenv import load_dotenv

load_dotenv()

NEWS_API_KEY = os.getenv("NEWS_API_KEY")  # Store in .env
NEWS_ENDPOINT = "https://newsapi.org/v2/everything"

# Mock events as fallback
mock_events = [
    {"id": 1, "text": "Gunshots reported near downtown park."},
    {"id": 2, "text": "Large protest forming in city center."},
    {"id": 3, "text": "Building fire at 5th Avenue."},
    {"id": 4, "text": "Suspicious package found near train station."}
]

def fetch_events() -> List[Dict]:
    """Return mock events (for testing / fallback)."""
    return mock_events

def fetch_real_time_events(query: str = "crime OR fire OR shooting") -> List[Dict]:
    """
    Fetch real-time news events from NewsAPI.
    """
    try:
        params = {
            "q": query,
            "sortBy": "publishedAt",
            "language": "en",
            "apiKey": NEWS_API_KEY,
            "pageSize": 10  # Limit for demo
        }
        response = requests.get(NEWS_ENDPOINT, params=params)
        response.raise_for_status()
        data = response.json()
        
        events = []
        for i, article in enumerate(data.get("articles", [])):
            events.append({
                "id": i + 1,
                "text": (article.get("title") or "") + " " + (article.get("description") or "")
            })
        if not events:
            print("No real-time news events found. Using mock events.")
            return mock_events
        return events
    except Exception as e:
        print(f"Error fetching real-time events: {e}. Using mock events instead.")
        return mock_events
