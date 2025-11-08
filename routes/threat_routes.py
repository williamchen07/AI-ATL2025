# routes/threat_routes.py
from fastapi import APIRouter
from services.data_source_service import (
    fetch_local_rss_feeds,
    fetch_police_feed,
    fetch_newsapi_events,
    fetch_all_real_events,  # fallback mock events
    detect_city_from_ip
)
from services.ai_reasoning_service import analyze_threat
from config.firebase_config import db

router = APIRouter()

@router.post("/process")
def process_threats():
    """
    Fetches real-time local events (RSS, Police, NewsAPI), analyzes their threat type,
    and saves them to Firebase. Falls back to mock events if none are found.
    """
    city = detect_city_from_ip()
    print(f"\n🌍 Detected city: {city}")

    # Fetch real-world data
    rss_events = fetch_local_rss_feeds(city)
    police_events = fetch_police_feed()
    newsapi_events = fetch_newsapi_events(city)

    print(f"RSS events fetched: {len(rss_events)}")
    print(f"Police events fetched: {len(police_events)}")
    print(f"NewsAPI events fetched: {len(newsapi_events)}")

    # Combine all real sources
    events = rss_events + police_events + newsapi_events

    if not events:
        print("⚠️ No real-time events found — using mock events.")
        events = fetch_all_real_events()

    saved_events = []

    for event in events:
        try:
            text = event.get("text") or event.get("title") or ""
            threat_type = analyze_threat(text)
            print(f"Event {event.get('id', '?')} analyzed as threat type: {threat_type}")
        except Exception as e:
            print(f"❌ Error analyzing threat: {e}")
            threat_type = "Unknown"

        # Save to Firestore
        try:
            doc_ref = db.collection("threats").document(str(event.get("id", len(saved_events) + 1)))
            doc_ref.set({
                "text": text,
                "type": threat_type
            })
            saved_events.append({
                "id": event.get("id", len(saved_events) + 1),
                "text": text,
                "type": threat_type
            })
            print(f"✅ Saved event {event.get('id', '?')} to Firestore.")
        except Exception as e:
            print(f"❌ Error saving event: {e}")

    print(f"\n💾 Total events saved: {len(saved_events)}")

    return {
        "status": "success",
        "city": city,
        "rss_count": len(rss_events),
        "police_count": len(police_events),
        "news_count": len(newsapi_events),
        "saved_count": len(saved_events),
        "events": saved_events
    }
