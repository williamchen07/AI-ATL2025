# services/data_source_service.py
import requests
import feedparser
from datetime import datetime, timedelta
import urllib3
from dotenv import load_dotenv
import os

load_dotenv()
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

NEWS_API_KEY = os.getenv("NEWS_API_KEY")
NEWS_ENDPOINT = "https://newsapi.org/v2/everything"

# Atlanta Police / GTPD feeds
ATL_POLICE_FEED = "https://data.atlantaga.gov/resource/3if7-3rjm.json"
GTPD_RSS_FEED = "https://police.gatech.edu/alerts/feed"

# Local RSS feeds (Atlanta + Georgia Tech + new)
RSS_FEEDS = [
    "https://www.ajc.com/rss/feed/",  # Atlanta Journal-Constitution
    "https://www.wsbtv.com/feed/",    # WSB-TV
    "https://www.11alive.com/feeds/rssFeed",  # NBC local affiliate
    "https://news.gatech.edu/rss",    # Georgia Tech News
    GTPD_RSS_FEED,                    # Georgia Tech Police Alerts
    "https://www.atlantadailyworld.com/feed",  # Atlanta Daily World
    "https://www.atlantapd.org/Home/Components/RssFeeds/RssFeed/View?ctID=5&cateIDs=25"  # Atlanta PD
]

# =====================================
# 🔹 CITY DETECTION
# =====================================
def detect_city_from_ip():
    try:
        response = requests.get("https://ipinfo.io/json", timeout=5)
        data = response.json()
        city = data.get("city", "Atlanta")
        print(f"🌍 Detected city: {city}")
        return city
    except Exception as e:
        print("Error detecting city:", e)
        return "Atlanta"

# =====================================
# 🔹 EVENT TYPE CLASSIFICATION
# =====================================
CRIME_KEYWORDS = {
    "Shooting": ["shooting", "gunfire", "shots fired", "homicide", "firearm"],
    "Theft": ["theft", "stolen", "robbery", "burglary", "larceny", "shoplifting"],
    "Suspicion": ["suspicious", "unknown activity", "disturbance", "loitering"]
}

def classify_event_by_keywords(text: str) -> str:
    text_lower = text.lower()
    for category, keywords in CRIME_KEYWORDS.items():
        for kw in keywords:
            if kw in text_lower:
                return category
    return "Other"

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
                        "published": published,
                        "type": classify_event_by_keywords(text)
                    })
            print(f"RSS FETCHED ITEMS ({url}): {len(feed.entries[:10])}")
        except Exception as e:
            print(f"Error reading RSS feed {url}: {e}")
    print(f"Total RSS events fetched: {len(all_items)}")
    return all_items

# =====================================
# 🔹 ATLANTA POLICE FEED FETCHER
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
        # fallback mock events
        data = [
            {"nature_of_incident": "Mock incident", "address": "Downtown Atlanta", "date_occurred": datetime.utcnow().isoformat()}
        ]

    events = []
    for i, item in enumerate(data):
        desc = (item.get("nature_of_incident", "") + " " + item.get("address", "")).strip()
        if desc:
            events.append({
                "id": f"police-{i}",
                "text": desc,
                "source": "Atlanta Police",
                "published": item.get("date_occurred", ""),
                "type": classify_event_by_keywords(desc)
            })
    print(f"Police incidents fetched: {len(events)}")
    return events

# =====================================
# 🔹 NEWSAPI FETCHER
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
        response = requests.get(NEWS_ENDPOINT, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        for i, a in enumerate(data.get("articles", [])):
            text = (a.get("title") or "") + " " + (a.get("description") or "")
            if text.strip():
                events.append({
                    "id": f"news-{i}",
                    "text": text,
                    "source": a.get("source", {}).get("name", ""),
                    "published": a.get("publishedAt", ""),
                    "type": classify_event_by_keywords(text)
                })
    except Exception as e:
        print(f"Error fetching NewsAPI events: {e}")
    print(f"NewsAPI events fetched: {len(events)}")
    return events

# =====================================
# 🔹 MAIN FETCH FUNCTION
# =====================================
def fetch_all_real_events():
    city = detect_city_from_ip()
    rss_events = fetch_local_rss_feeds(city)
    police_events = fetch_police_feed()
    newsapi_events = fetch_newsapi_events(city)
    total_events = rss_events + police_events + newsapi_events
    print(f"💻 Fetched total real events: {len(total_events)}")
    return total_events
