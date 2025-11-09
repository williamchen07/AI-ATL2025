# services/data_source_service.py
import requests
import feedparser
from datetime import datetime, timedelta
import urllib3
from dotenv import load_dotenv
import os
from services.firebase_service import (
    db,
    save_threat,
    reset_threats_collection,
    classify_threat
)

from geopy.geocoders import Nominatim

geolocator = Nominatim(user_agent="crime-watch-ai")


load_dotenv()
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

NEWS_API_KEY = os.getenv("NEWS_API_KEY")
NEWS_ENDPOINT = "https://newsapi.org/v2/everything"

# Atlanta Police / GTPD feeds
ATL_POLICE_FEED = "https://data.atlantaga.gov/resource/3if7-3rjm.json"
GTPD_RSS_FEED = "https://police.gatech.edu/alerts/feed"

# Local RSS feeds (Atlanta + Georgia Tech + Atlanta PD Open Data)
RSS_FEEDS = [
    "https://www.ajc.com/rss/feed/",  
    "https://www.wsbtv.com/feed/",    
    "https://www.11alive.com/feeds/rssFeed",  
    "https://news.gatech.edu/rss",    
    GTPD_RSS_FEED,                    
    "https://www.atlantadailyworld.com/feed",
    "https://opendata.atlantapd.org/api/feed/rss/2.0"  # NEW: Atlanta PD Open Data RSS
]

# =====================================
# 🔹 CITY DETECTION
# =====================================
def detect_city_from_ip():
    try:
        response = requests.get("https://ipinfo.io/json", timeout=5)
        data = response.json()
        # Force city to Atlanta for consistency
        city = "Atlanta"
        print(f"🌍 Detected city: {city}")
        return city
    except Exception as e:
        print("Error detecting city:", e)
        return "Atlanta"


# =====================================
# 🔹 RSS FEED FETCHER
# =====================================
def fetch_local_rss_feeds(city):
    all_items = []
    headers = {"User-Agent": "Mozilla/5.0 (compatible; AI-ATL/1.0)"}

    for url in RSS_FEEDS:
        try:
            print(f"Fetching RSS feed: {url}")
            feed = feedparser.parse(requests.get(url, headers=headers, timeout=10).content)
            for i, entry in enumerate(feed.entries[:10]):
                text = (entry.get("title") or "") + " " + (entry.get("summary") or "")
                published = entry.get("published", "")
                if text.strip():
                    all_items.append({
                        "id": f"rss-{i}-{url}",
                        "text": text,
                        "source": url,
                        "published": published
                    })
            print(f"RSS FETCHED ITEMS ({url}): {len(feed.entries[:10])}")
        except Exception as e:
            print(f"Error reading RSS feed {url}: {e}")
    print(f"Total RSS events fetched: {len(all_items)}")
    return all_items

# =====================================
# 🔹 ATLANTA POLICE FEED
# =====================================
def fetch_police_feed():
    try:
        since_time = (datetime.utcnow() - timedelta(days=1)).isoformat()
        url = f"{ATL_POLICE_FEED}?$where=date_occurred>='{since_time}'&$limit=50"
        print("Fetching Atlanta Police feed:", url)
        response = requests.get(url, verify=False, timeout=10)
        data = response.json() if response.status_code == 200 else []
    except Exception as e:
        print("Error fetching Atlanta Police feed:", e)
        data = [
            {"nature_of_incident": "Mock incident", "address": "Downtown Atlanta", "date_occurred": datetime.utcnow().isoformat()}
        ]

    events = []
    for i, item in enumerate(data):
        desc = (item.get("nature_of_incident", "") + " " + item.get("address", "")).strip()
        if desc:
            threat_type = classify_threat(desc)
            events.append({
                "id": f"police-{i}",
                "text": desc,
                "source": "Atlanta Police",
                "published": item.get("date_occurred", ""),
                "type": threat_type
            })
    print(f"Police incidents fetched: {len(events)}")
    return events

# =====================================
# 🔹 NEWSAPI FETCHER (City-specific)
# NOTE: NewsAPI events will NOT be shown on frontend
# =====================================
def fetch_newsapi_events(city: str, query: str = "crime OR fire OR shooting", page_size: int = 10):
    events = []
    if not NEWS_API_KEY:
        print("No NEWS_API_KEY provided; skipping NewsAPI fetch.")
        return events

    try:
        params = {
            "q": f"{query} {city}",
            "sortBy": "publishedAt",
            "language": "en",
            "apiKey": NEWS_API_KEY,
            "pageSize": page_size
        }
        print(f"Fetching NewsAPI events for city: {city}")
        response = requests.get(NEWS_ENDPOINT, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()
        for i, article in enumerate(data.get("articles", [])):
            text = (article.get("title") or "") + " " + (article.get("description") or "")
            if text.strip():
                threat_type = classify_threat(text)
                events.append({
                    "id": f"news-{i}",
                    "text": text,
                    "source": "NewsAPI",  # Mark as NewsAPI
                    "published": article.get("publishedAt", ""),
                    "type": threat_type
                })
    except Exception as e:
        print(f"Error fetching NewsAPI events: {e}")
    print(f"NewsAPI events fetched: {len(events)} (will NOT be shown on frontend)")
    return events

# =====================================
# 🔹 MAIN FETCH FUNCTION
# =====================================
def fetch_all_real_events():
    """Fetch all events, classify them, and save to Firebase (reset collection on startup)."""
    reset_threats_collection()
    city = detect_city_from_ip()

    rss_events = fetch_local_rss_feeds(city)
    police_events = fetch_police_feed()
    newsapi_events = fetch_newsapi_events(city)

    total_events = rss_events + police_events + newsapi_events
    print(f"💻 Total events fetched: {len(total_events)}")

    for event in total_events:
        event_type = save_threat(event["text"])
        print(f"✅ Event saved: {event['text'][:50]}... Type: {event_type}")

    return total_events

def get_event_coordinates(event):
    """
    Try to extract coordinates from address, fallback to Atlanta center.
    """
    address = event.get("address") or event.get("location") or "Atlanta, GA"
    try:
        loc = geolocator.geocode(address, timeout=10)
        if loc:
            return loc.latitude, loc.longitude
    except Exception as e:
        print("❌ Geocoding error:", e)
    # Fallback to Atlanta coordinates
    return 33.7490, -84.3880