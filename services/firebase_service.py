import firebase_admin
from firebase_admin import credentials, firestore

if not firebase_admin._apps:
    cred = credentials.Certificate("firebase_credentials.json")
    firebase_admin.initialize_app(cred)

db = firestore.client()

def save_threat(event_id: int, text: str, threat_type: str):
    """Saves a threat to Firebase categorized by type."""
    doc_ref = db.collection("threats").document(str(event_id))
    doc_ref.set({
        "text": text,
        "type": threat_type
    })
