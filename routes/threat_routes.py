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
from services.mock_crimes_service import generate_mock_crimes, save_mock_crimes_to_firestore, create_klaus_bomb_threat, KLAUS_THREAT_ID
from fastapi import Query
from geopy.distance import geodesic

router = APIRouter()

@router.post("/process")
def process_threats():
    """
    Fetches real-time local events (RSS, Police, NewsAPI), analyzes their threat type,
    saves them to Firebase. Also generates mock Atlanta crimes including Klaus bomb threat.
    Adds coordinates and severity with PROPER classification.
    
    NOTE: Only mock crimes (MockCrimeService) and GTPD will be shown on frontend.
    NewsAPI events are stored but filtered out on frontend.
    """
    from services.data_source_service import get_event_coordinates

    # RESET collection to prevent duplicates
    reset_threats_collection()
    print("🗑️ Cleared all existing threats to prevent duplicates")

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
    
    # Add mock crimes to events list FIRST (before processing other events)
    events = mock_crimes + events

    saved_events = []
    saved_ids = set()  # Track saved IDs to prevent duplicates

    # Process and save all events (but only mock crimes will be shown on frontend)
    for i, event in enumerate(events):
        try:
            event_id = event.get("id")
            
            # Skip if already saved (prevent duplicates)
            if event_id and event_id in saved_ids:
                print(f"⏭️ Skipping duplicate event: {event_id}")
                continue
            
            text = event.get("text") or event.get("description") or event.get("title") or ""
            
            # Get threat type - use pre-classified if available, otherwise classify
            threat_type = event.get("type")
            if not threat_type or threat_type == "Unknown":
                threat_type = classify_threat(text)
            
            # Get severity - use pre-assigned if available, otherwise calculate from type
            severity = event.get("severity")
            if severity is None:
                severity = get_severity_for_threat_type(threat_type)
            
            print(f"Event {event_id or i} analyzed as: {threat_type}, severity: {severity}")
        except Exception as e:
            print(f"❌ Error analyzing threat: {e}")
            threat_type = "Unknown"
            severity = 1

        # Get coordinates (use pre-assigned if available)
        lat = event.get("lat")
        lon = event.get("lon")
        if lat is None or lon is None:
            lat, lon = get_event_coordinates(event)

        # Save to Firestore with the event's ID to prevent duplicates
        try:
            saved_type = save_threat(
                text=text,
                threat_type=threat_type,
                lat=lat,
                lon=lon,
                severity=severity,
                neighborhood=event.get("neighborhood"),
                source=event.get("source"),
                threat_id=event_id  # Pass the ID to prevent duplicates
            )
            
            if event_id:
                saved_ids.add(event_id)
            
            saved_events.append({
                "id": event_id or f"event_{len(saved_events)+1}",
                "text": text,
                "type": saved_type,
                "lat": lat,
                "lon": lon,
                "severity": severity,
                "neighborhood": event.get("neighborhood"),
                "source": event.get("source")
            })
            
            if threat_type == "Bomb Threat":
                print(f"🚨 CRITICAL BOMB THREAT SAVED: {text[:60]}... at ({lat:.4f}, {lon:.4f}) (Severity: {severity})")
            elif threat_type == "Vandalism":
                print(f"⚠️ Low-severity vandalism saved: {text[:60]}... (Severity: {severity})")
            else:
                print(f"✅ Saved event to Firestore (Type: {threat_type}, Severity: {severity})")
        except Exception as e:
            print(f"❌ Error saving event: {e}")

    print(f"\n💾 Total UNIQUE events saved: {len(saved_events)}")
    
    # Count mock crimes
    mock_count = len([e for e in saved_events if e.get("source") in ["MockCrimeService", "Georgia Tech Police Department"]])
    print(f"📊 Mock crimes (will show on frontend): {mock_count}")
    print(f"📊 Other events (stored but hidden): {len(saved_events) - mock_count}")
    
    # Find and highlight the Klaus bomb threat
    klaus_threat = next((e for e in saved_events if e.get("id") == KLAUS_THREAT_ID), None)
    if klaus_threat:
        print(f"\n🚨 KLAUS BOMB THREAT CONFIRMED IN DATABASE:")
        print(f"   ID: {klaus_threat['id']}")
        print(f"   Location: ({klaus_threat['lat']}, {klaus_threat['lon']})")
        print(f"   Severity: {klaus_threat['severity']}/5")
        print(f"   Text: {klaus_threat['text'][:80]}...")

    return {
        "status": "success",
        "city": city,
        "rss_count": len(rss_events),
        "police_count": len(police_events),
        "news_count": len(newsapi_events),
        "mock_count": mock_count,
        "saved_count": len(saved_events),
        "klaus_threat_included": klaus_threat is not None,
        "note": "Only MockCrimeService threats will be visible on frontend. Database was reset to prevent duplicates.",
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
    Returns UNIQUE threats only (no duplicates).
    
    NOTE: Frontend filters to show only MockCrimeService threats.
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
        seen_ids = set()  # Track IDs to prevent duplicates

        for doc in docs:
            data = doc.to_dict()
            
            # Get threat ID (use doc ID if not in data)
            threat_id = data.get("id") or doc.id
            
            # Skip duplicates
            if threat_id in seen_ids:
                continue
            
            seen_ids.add(threat_id)
            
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
                        "id": threat_id,
                        "lat": threat_lat,
                        "lon": threat_lon,
                        "neighborhood": data.get("neighborhood"),
                        "severity": severity,
                        "source": data.get("source"),  # Include source for filtering
                        "text": data.get("text"),
                        "type": data.get("type"),
                        "distance_km": round(distance, 2)
                    })

        # Sort by severity (highest first), then by distance (closest first)
        events.sort(key=lambda x: (-x["severity"], x["distance_km"]))
        
        # Limit to requested number
        events = events[:limit]
        
        print(f"📍 Fetched {len(events)} UNIQUE threats within {radius_km}km (no duplicates)")
        
        # Count mock crimes
        mock_count = len([e for e in events if e.get("source") in ["MockCrimeService", "Georgia Tech Police Department"]])
        print(f"   Mock crimes: {mock_count}, Other: {len(events) - mock_count}")
        
        # Check if Klaus bomb threat is in results
        klaus_in_results = any(e.get("id") == KLAUS_THREAT_ID for e in events)
        if klaus_in_results:
            print("🚨 Klaus bomb threat included in results")

        return {
            "status": "success",
            "events": events,
            "total_found": len(events),
            "mock_count": mock_count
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