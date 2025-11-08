from services.ai_reasoning_service import analyze_threat
from services.data_source_service import fetch_events
from services.firebase_service import save_threat

def categorize_threat(event_text: str) -> str:
    """
    Uses AI to determine the type of threat.
    Returns a string like 'Gunfire', 'Protest', 'Fire', etc.
    """
    prompt = f"Classify the following threat into one word type: {event_text}"
    threat_type = analyze_threat(prompt)
    return threat_type.strip()

def process_and_save_threats():
    """
    Fetches events, categorizes them using AI, and saves them to Firebase.
    """
    events = fetch_events()
    for event in events:
        threat_type = categorize_threat(event['text'])
        save_threat(event['id'], event['text'], threat_type)
        print(f"Saved event {event['id']} as {threat_type}")
