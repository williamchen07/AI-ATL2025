import firebase_admin
from firebase_admin import credentials, firestore
import os

# 🔹 FIREBASE INITIALIZATION
THREATS_COLLECTION = "threats"

if not firebase_admin._apps:
    cred_path = os.path.join(os.getcwd(), "/Users/williamchen/Documents/GitHub/AI-ATL2025/newCredentials.json")  # adjust path if needed
    cred = credentials.Certificate(cred_path)
    firebase_admin.initialize_app(cred)

db = firestore.client()

# =====================================
# 🔹 RESET COLLECTION
# =====================================
def reset_threats_collection():
    """Deletes all documents in the 'threats' collection."""
    print("Resetting Firestore threats collection...")
    docs = db.collection(THREATS_COLLECTION).stream()
    for doc in docs:
        db.collection(THREATS_COLLECTION).document(doc.id).delete()
    print("Firestore threats collection reset complete.")

# =====================================
# 🔹 SIMPLE THREAT CLASSIFIER
# =====================================
def classify_threat(text: str) -> str:
    """Classifies the event text into Shooting, Theft, Suspicion, or Other."""
    text_lower = text.lower()
    if any(word in text_lower for word in ["shooting", "gun", "firearm", "shot", "shoot"]):
        return "Shooting"
    elif any(word in text_lower for word in ["theft", "stolen", "robbery", "burglary", "shoplifting"]):
        return "Theft"
    elif any(word in text_lower for word in ["suspicious", "vandalism", "assault", "fight", "attack"]):
        return "Suspicion"
    else:
        return "Other"

# =====================================
# 🔹 SAVE TO FIRESTORE
# =====================================
def save_threat(text: str):
    """Saves a threat to Firestore with auto-generated document ID."""
    threat_type = classify_threat(text)
    db.collection(THREATS_COLLECTION).document().set({
        "text": text,
        "type": threat_type
    })
    return threat_type
