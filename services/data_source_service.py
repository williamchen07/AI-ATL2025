# services/data_source_service.py
from typing import List, Dict
import requests
import os
from dotenv import load_dotenv
import feedparser
from datetime import datetime
import socket

load_dotenv()

NEWS_API_KEY = os.getenv("NEWS_API_KEY")  # Store in .env
NEWS_ENDPOINT = "https://newsapi.org/v2/everything"

# Atlanta-specific RSS feeds
RSS_FEEDS = [
    "https://www.wsbtv.com/rss/local/",         # WSB-TV Local
    "https://www.ajc.com/rss/"                  # Atlanta Journal-Constitution
]

# Atlanta Police JSON feed (open data)
POLICE_FEED_URL = "https://opendata.atlantaga.gov/resource/3if7-3rjm.json"

# Mock events as fallback
mock_events = [
    {"id": 1, "text": "Gunshots reported near downtown park."},
    {"id": 2, "text": "Large protest forming in city center."},
    {"id": 3, "text": "Building fire at 5th Avenue."},
    {"id": 4, "text": "Suspicious package found near train station."}
]

def get_local_city() -> str:
    """Attempt to detect city via IP geolocation."""
    try:
        res = requests.get("https://ipinfo.io", timeout=5)
        data = res.json()
        return data.get("city", "Atlanta")  # Default to Atlanta
    except Exception:
        return "Atlanta"

def fetch_rss_events(city: str) -> List[Dict]:
    """Fetch events from city-specific RSS feeds."""
    events = []
    for feed_url in RSS_FEEDS:
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries:
                # Only include entries with the city in title/summary
                text = (entry.get("title") or "") + " " + (entry.get("summary") or "")
                if city.lower() in text.lower():
                    events.append({
                        "id": len(events) + 1,
                        "text": text,
                        "date": getattr(entry, 'published', None)
                    })
        except Exception as e:
            print(f"Error fetching RSS feed {feed_url}: {e}")
    print(f"RSS events fetched: {len(events)}")
    return events

def fetch_police_feed(city: str, limit: int = 50) -> List[Dict]:
    """Fetch recent Atlanta Police incidents via open JSON feed."""
    events = []
    try:
        params = {
            "$limit": limit,
            "$order": "date_occurred DESC"
        }
        # Bypass SSL cert issues for dev/testing
        response = requests.get(POLICE_FEED_URL, params=params, verify=False, timeout=5)
        data = response.json()
        for i, incident in enumerate(data):
            desc = incident.get("offense_description", "")
            loc = incident.get("address", "")
            text = f"{desc} at {loc}"
            if city.lower() in text.lower() or True:  # Optional filter
                events.append({
                    "id": i + 1,
                    "text": text,
                    "date": incident.get("date_occurred")
                })
    except Exception as e:
        print(f"Error fetching {city} police JSON feed: {e}")
    print(f"Police feed events fetched: {len(events)}")
    return events

def fetch_newsapi_events(city: str, query: str = "crime OR fire OR shooting", page_size: int = 10) -> List[Dict]:
    """Fetch NewsAPI articles filtered by city."""
    events = []
    try:
        params = {
            "q": f"{query} {city}",
            "sortBy": "publishedAt",
            "language": "en",
            "apiKey": NEWS_API_KEY,
            "pageSize": page_size
        }
        response = requests.get(NEWS_ENDPOINT, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()
        for i, article in enumerate(data.get("articles", [])):
            text = (article.get("title") or "") + " " + (article.get("description") or "")
            if city.lower() in text.lower():
                events.append({
                    "id": i + 1,
                    "text": text,
                    "date": article.get("publishedAt")
                })
    except Exception as e:
        print(f"Error fetching NewsAPI events: {e}")
    print(f"NewsAPI events fetched: {len(events)}")
    return events

def fetch_real_time_events() -> List[Dict]:
    """Fetch local real-time events, combining RSS, police feed, NewsAPI, or fallback."""
    city = get_local_city()
    events = []

    # Pull from multiple sources
    events.extend(fetch_rss_events(city))
    events.extend(fetch_police_feed(city))
    events.extend(fetch_newsapi_events(city))

    # Deduplicate by text
    unique_texts = set()
    deduped = []
    for event in events:
        if event["text"] not in unique_texts:
            unique_texts.add(event["text"])
            deduped.append(event)

    # Sort by date if available, else leave as is
    deduped.sort(key=lambda x: x.get("date") or datetime.now().isoformat(), reverse=True)

    if not deduped:
        print("No local events found. Using mock events.")
        return mock_events

    print(f"Events fetched: {len(deduped)}")
    return deduped
