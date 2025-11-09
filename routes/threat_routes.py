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
from fastapi import Query
from geopy.distance import geodesic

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

    MAX_EVENTS_PER_SOURCE = 5  # tweak as needed

    # Fetch and limit events
    rss_events = fetch_local_rss_feeds(city)[:MAX_EVENTS_PER_SOURCE]
    police_events = fetch_police_feed()[:MAX_EVENTS_PER_SOURCE]
    newsapi_events = fetch_newsapi_events(city, page_size=MAX_EVENTS_PER_SOURCE)

    print(f"RSS events fetched: {len(rss_events)}")
    print(f"Police events fetched: {len(police_events)}")
    print(f"NewsAPI events fetched: {len(newsapi_events)}")

    # Combine all sources
    events = rss_events + police_events + newsapi_events

    # Fallback if no real events
    if not events:
        print("⚠️ No real-time events found — using fetch_all_real_events() fallback.")
        events = fetch_all_real_events()[:MAX_EVENTS_PER_SOURCE]

    # Add generated mock crimes (limit to 5)
    mock_crimes = generate_mock_crimes(5)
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
            saved_type = save_threat(
                text=text,
                threat_type=threat_type,
                lat=lat,
                lon=lon,
                severity=severity,
                neighborhood=event.get("neighborhood"),
                source=event.get("source"),
            )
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

@router.get("/fetch_recent")
def fetch_recent_threats(
    lat: float = Query(..., description="User latitude"),
    lon: float = Query(..., description="User longitude"),
    radius_km: float = Query(5, description="Radius in kilometers"),
    limit: int = Query(50, description="Maximum number of threats to return")
):
    """
    Fetch threats from Firestore near the given location within radius_km.
    """
    from google.cloud import firestore

    try:
        threats_ref = db.collection("threats").order_by("timestamp", direction=firestore.Query.DESCENDING).limit(limit)
        docs = threats_ref.stream()

        events = []
        user_location = (lat, lon)

        for doc in docs:
            data = doc.to_dict()
            threat_location = (data.get("lat"), data.get("lon"))

            if threat_location[0] is not None and threat_location[1] is not None:
                distance = geodesic(user_location, threat_location).km
                if distance <= radius_km:
                    events.append({
                        "id": data.get("id"),
                        "lat": data.get("lat"),
                        "lon": data.get("lon"),
                        "neighborhood": data.get("neighborhood"),
                        "severity": str(data.get("severity", "Unknown")),
                        "source": data.get("source"),
                        "text": data.get("text"),
                        "type": data.get("type"),
                        "distance_km": round(distance, 2)
                    })

        return {"status": "success", "events": events}

    except Exception as e:
        print(f"❌ Error fetching threats: {e}")
        return {"status": "error", "message": str(e), "events": []}