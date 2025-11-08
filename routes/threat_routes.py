# routes/threat_routes.py
from fastapi import APIRouter, Query
from services.data_source_service import fetch_events, fetch_real_time_events
from services.ai_reasoning_service import analyze_threat
from config.firebase_config import db

router = APIRouter()

@router.post("/process")
def process_threats(use_real_time: bool = Query(False, description="Fetch real-time events if True")):
    """
    Fetches events (mock or real-time), analyzes their threat type, and saves them to Firebase.
    
    Parameters:
    - use_real_time (bool): If True, fetch events from real APIs; otherwise, use mock events.
    """
    # Fetch events
    events = fetch_real_time_events() if use_real_time else fetch_events()
    print("Events fetched:", events)
    saved_events = []

    if not events:
        print("No events fetched!")
    else:
        print(f"Fetched {len(events)} events.")

    # Process each event
    for event in events:
        # Use AI to categorize threat type (mock or real analysis)
        try:
            threat_type = analyze_threat(event["text"])
            print(f"Event {event['id']} analyzed as threat type: {threat_type}")
        except Exception as e:
            print(f"Error analyzing threat for event {event['id']}: {e}")
            threat_type = "Unknown"

        # Save to Firebase
        try:
            doc_ref = db.collection("threats").document(str(event["id"]))
            doc_ref.set({
                "text": event["text"],
                "type": threat_type
            })
            saved_events.append({
                "id": event["id"],
                "text": event["text"],
                "type": threat_type
            })
            print(f"Saved event {event['id']} to Firestore.")
        except Exception as e:
            print(f"Error saving event {event['id']} to Firebase: {e}")

    print(f"Total events saved: {len(saved_events)}")
    return {
        "status": "success",
        "saved_count": len(saved_events),
        "events": saved_events
    }
