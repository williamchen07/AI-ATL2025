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
from services.firebase_service import db, save_threat, reset_threats_collection, classify_threat
from services.mock_crimes_service import generate_mock_crimes, save_mock_crimes_to_firestore  # NEW

router = APIRouter()

@router.post("/process")
def process_threats():
    """
    Fetches real-time local events (RSS, Police, NewsAPI), analyzes their threat type,
    saves them to Firebase, and also generates mock Atlanta crimes.
    Adds coordinates and severity.
    """
    from services.data_source_service import get_event_coordinates

    THREAT_SEVERITY = {
        "Fire": 3,
        "Shooting": 5,
        "Robbery": 4,
        "Unknown": 1,
        "Other": 2
    }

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

    # If no real events, fallback to your existing mock/fallback
    if not events:
        print("⚠️ No real-time events found — using fetch_all_real_events() fallback.")
        events = fetch_all_real_events()

    # 🔹 Add generated mock crimes (always include for testing)
    mock_crimes = generate_mock_crimes(20)  # generate 20 mock crimes
    save_mock_crimes_to_firestore(db, mock_crimes)
    events += mock_crimes

    saved_events = []

    for i, event in enumerate(events):
        try:
            text = event.get("text") or event.get("description") or event.get("title") or ""
            threat_type = analyze_threat(text)
            severity = THREAT_SEVERITY.get(threat_type, 2)
            print(f"Event {event.get('id', '?')} analyzed as threat type: {threat_type}, severity: {severity}")
        except Exception as e:
            print(f"❌ Error analyzing threat: {e}")
            threat_type = "Unknown"
            severity = 1

        # Get coordinates
        lat, lon = get_event_coordinates(event)

        # Save to Firestore
        try:
            saved_type = save_threat(text)
            saved_events.append({
                "id": event.get("id", len(saved_events)+1),
                "text": text,
                "type": saved_type,
                "lat": lat,
                "lon": lon,
                "severity": severity
            })
            print(f"✅ Saved event {event.get('id', '?')} to Firestore with coordinates and severity.")
        except Exception as e:
            print(f"❌ Error saving event: {e}")

    print(f"\n💾 Total events saved: {len(saved_events)}")

    return {
        "status": "success",
        "city": city,
        "rss_count": len(rss_events),
        "police_count": len(police_events),
        "news_count": len(newsapi_events),
        "mock_count": len(mock_crimes),
        "saved_count": len(saved_events),
        "events": saved_events
    }


def fetch_recent_threats(limit=50):
    """
    Fetch the most recent threats from Firestore (or in-memory) with lat/lon info.
    Returns a list of dicts: {"lat":..., "lon":..., "type":..., "text":...}
    """
    from services.firebase_service import db  # use your existing Firestore client

    threats_ref = db.collection("threats").order_by("timestamp", direction="DESCENDING").limit(limit)
    docs = threats_ref.stream()

    threats = []
    for doc in docs:
        data = doc.to_dict()
        if data.get("lat") and data.get("lon"):
            threats.append({
                "lat": data["lat"],
                "lon": data["lon"],
                "type": data.get("type", "Unknown"),
                "text": data.get("text", "")
            })
    return threats

