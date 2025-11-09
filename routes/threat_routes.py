# routes/threat_routes.py
from fastapi import APIRouter
from services.data_source_service import (
    fetch_local_rss_feeds,
    fetch_police_feed,
    fetch_newsapi_events,
    fetch_all_real_events,
    detect_city_from_ip
)
from services.ai_reasoning_service import analyze_threat
from services.firebase_service import db, save_threat, reset_threats_collection, classify_threat, get_severity_for_threat_type
from services.mock_crimes_service import generate_mock_crimes, save_mock_crimes_to_firestore, create_klaus_bomb_threat
from fastapi import Query
from geopy.distance import geodesic

router = APIRouter()

@router.post("/process")
def process_threats():
    """
    Fetches real-time local events (RSS, Police, NewsAPI), analyzes their threat type,
    saves them to Firebase. Also generates mock Atlanta crimes including Klaus bomb threat.
    Adds coordinates and severity with PROPER classification.
    """
    from services.data_source_service import get_event_coordinates

    city = detect_city_from_ip()
    print(f"\n🌍 Detected city: {city}")

    MAX_EVENTS_PER_SOURCE = 5

    # Fetch events from various sources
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

    # Generate mock crimes (4 random + Klaus bomb threat)
    print("\n🎯 Generating mock crimes...")
    mock_crimes = generate_mock_crimes(count=4, include_klaus_threat=True)
    
    # Save mock crimes first to ensure Klaus threat is in DB
    save_mock_crimes_to_firestore(db, mock_crimes)
    
    # Add mock crimes to events list
    events += mock_crimes

    saved_events = []

    # Process and save all events
    for i, event in enumerate(events):
        try:
            text = event.get("text") or event.get("description") or event.get("title") or ""
            
            # Get threat type - use pre-classified if available, otherwise classify
            threat_type = event.get("type")
            if not threat_type or threat_type == "Unknown":
                threat_type = classify_threat(text)
            
            # Get severity - use pre-assigned if available, otherwise calculate from type
            severity = event.get("severity")
            if severity is None:
                severity = get_severity_for_threat_type(threat_type)
            
            print(f"Event {event.get('id', i)} analyzed as: {threat_type}, severity: {severity}")
        except Exception as e:
            print(f"❌ Error analyzing threat: {e}")
            threat_type = "Unknown"
            severity = 1

        # Get coordinates (use pre-assigned if available)
        lat = event.get("lat")
        lon = event.get("lon")
        if lat is None or lon is None:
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
                "id": event.get("id", f"event_{len(saved_events)+1}"),
                "text": text,
                "type": saved_type,
                "lat": lat,
                "lon": lon,
                "severity": severity,
                "neighborhood": event.get("neighborhood")
            })
            
            if threat_type == "Bomb Threat":
                print(f"🚨 CRITICAL BOMB THREAT SAVED: {text[:60]}... (Severity: {severity})")
            elif threat_type == "Vandalism":
                print(f"⚠️ Low-severity vandalism saved: {text[:60]}... (Severity: {severity})")
            else:
                print(f"✅ Saved event to Firestore (Type: {threat_type}, Severity: {severity})")
        except Exception as e:
            print(f"❌ Error saving event: {e}")

    print(f"\n💾 Total events saved: {len(saved_events)}")
    
    # Find and highlight the Klaus bomb threat
    klaus_threat = next((e for e in saved_events if e.get("type") == "Bomb Threat"), None)
    if klaus_threat:
        print(f"\n🚨 KLAUS BOMB THREAT CONFIRMED IN DATABASE:")
        print(f"   Location: ({klaus_threat['lat']}, {klaus_threat['lon']})")
        print(f"   Severity: {klaus_threat['severity']}/5")
        print(f"   Text: {klaus_threat['text'][:80]}...")

    return {
        "status": "success",
        "city": city,
        "rss_count": len(rss_events),
        "police_count": len(police_events),
        "news_count": len(newsapi_events),
        "mock_count": len(mock_crimes),
        "saved_count": len(saved_events),
        "klaus_threat_included": klaus_threat is not None,
        "events": saved_events[:10]  # Return first 10 for preview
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
    Prioritizes high-severity threats.
    """
    from google.cloud import firestore

    try:
        threats_ref = db.collection("threats").order_by(
            "timestamp", 
            direction=firestore.Query.DESCENDING
        ).limit(limit * 2)  # Fetch more to account for filtering
        docs = threats_ref.stream()

        events = []
        user_location = (lat, lon)

        for doc in docs:
            data = doc.to_dict()
            threat_lat = data.get("lat")
            threat_lon = data.get("lon")

            if threat_lat is not None and threat_lon is not None:
                threat_location = (threat_lat, threat_lon)
                distance = geodesic(user_location, threat_location).km
                
                if distance <= radius_km:
                    # Ensure severity is properly set
                    severity = data.get("severity")
                    if severity is None:
                        threat_type = data.get("type", "Unknown")
                        severity = get_severity_for_threat_type(threat_type)
                    
                    events.append({
                        "id": data.get("id") or doc.id,
                        "lat": threat_lat,
                        "lon": threat_lon,
                        "neighborhood": data.get("neighborhood"),
                        "severity": severity,
                        "source": data.get("source"),
                        "text": data.get("text"),
                        "type": data.get("type"),
                        "distance_km": round(distance, 2)
                    })

        # Sort by severity (highest first), then by distance (closest first)
        events.sort(key=lambda x: (-x["severity"], x["distance_km"]))
        
        # Limit to requested number
        events = events[:limit]
        
        print(f"📍 Fetched {len(events)} threats within {radius_km}km")
        
        # Check if Klaus bomb threat is in results
        klaus_in_results = any(e.get("type") == "Bomb Threat" for e in events)
        if klaus_in_results:
            print("🚨 Klaus bomb threat included in results")

        return {
            "status": "success",
            "events": events,
            "total_found": len(events)
        }

    except Exception as e:
        print(f"❌ Error fetching threats: {e}")
        return {"status": "error", "message": str(e), "events": []}


@router.post("/create_klaus_threat")
def create_klaus_threat_endpoint():
    """
    Manual endpoint to create Klaus bomb threat if needed.
    """
    try:
        klaus_threat = create_klaus_bomb_threat()
        save_mock_crimes_to_firestore(db, [klaus_threat])
        
        return {
            "status": "success",
            "message": "Klaus bomb threat created successfully",
            "threat": klaus_threat
        }
    except Exception as e:
        print(f"❌ Error creating Klaus threat: {e}")
        return {
            "status": "error",
            "message": str(e)
        }