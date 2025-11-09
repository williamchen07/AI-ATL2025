# services/firebase_service.py
import firebase_admin
from firebase_admin import credentials, firestore
import os

# 🔹 FIREBASE INITIALIZATION
THREATS_COLLECTION = "threats"

# Load credentials path from environment or default file
cred_path = os.getenv(
    "GOOGLE_APPLICATION_CREDENTIALS",
    os.path.join(os.getcwd(), "FirebaseKey.json")
)

if not os.path.exists(cred_path):
    raise FileNotFoundError(f"❌ Firebase key file not found at: {cred_path}")

# Initialize Firebase only once
if not firebase_admin._apps:
    print(f"🔑 Initializing Firebase using credentials at: {cred_path}")
    cred = credentials.Certificate(cred_path)
    firebase_admin.initialize_app(cred)

db = firestore.client()

# =====================================
# 🔹 RESET COLLECTION
# =====================================
def reset_threats_collection():
    """Deletes all documents in the 'threats' collection to prevent duplicates."""
    print("🗑️ Resetting Firestore threats collection...")
    docs = db.collection(THREATS_COLLECTION).stream()
    deleted_count = 0
    for doc in docs:
        db.collection(THREATS_COLLECTION).document(doc.id).delete()
        deleted_count += 1
    print(f"✅ Firestore threats collection reset complete. Deleted {deleted_count} documents.")

# =====================================
# 🔹 IMPROVED THREAT CLASSIFIER (NO "Other")
# =====================================
def classify_threat(text: str) -> str:
    """Classifies the event text into appropriate threat categories."""
    text_lower = text.lower()

    if any(word in text_lower for word in ["bomb", "explosive", "bombing", "detonation", "device"]):
        return "Bomb Threat"
    if any(word in text_lower for word in ["shooting", "gun", "firearm", "shot", "shoot", "gunfire", "gunshot"]):
        return "Shooting"
    if any(word in text_lower for word in ["robbery", "armed robbery", "holdup", "stick up", "rob"]):
        return "Robbery"
    if any(word in text_lower for word in ["assault", "fight", "attack", "violence", "battery", "beating", "stabbing"]):
        return "Assault"
    if any(word in text_lower for word in ["theft", "stolen", "burglary", "shoplifting", "steal", "break-in", "larceny"]):
        return "Theft"
    if any(word in text_lower for word in ["vandalism", "vandalize", "graffiti", "property damage", "defacement"]):
        return "Vandalism"
    if any(word in text_lower for word in ["suspicious", "suspect behavior", "loitering", "prowler", "trespassing"]):
        return "Suspicion"

    return "Suspicion"  # Default instead of "Other"

# =====================================
# 🔹 SAVE TO FIRESTORE (NO DUPLICATES)
# =====================================
def save_threat(text: str, threat_type: str = "Unknown", lat=None, lon=None, severity=None, neighborhood=None, source=None, threat_id=None):
    """Save threat to Firestore with duplicate prevention."""
    if threat_type == "Unknown" or not threat_type:
        threat_type = classify_threat(text)

    if severity is None:
        severity = get_severity_for_threat_type(threat_type)

    threat_data = {
        "text": text,
        "type": threat_type,
        "lat": lat,
        "lon": lon,
        "severity": severity,
        "neighborhood": neighborhood,
        "source": source,
        "timestamp": firestore.SERVER_TIMESTAMP,
    }

    if threat_id:
        threat_data["id"] = threat_id
        doc_ref = db.collection(THREATS_COLLECTION).document(threat_id)
        if doc_ref.get().exists:
            print(f"✓ Threat {threat_id} already exists — skipping duplicate")
            return threat_type
        doc_ref.set(threat_data)
        print(f"✅ Saved threat with fixed ID: {threat_id}")
    else:
        doc_ref = db.collection(THREATS_COLLECTION).add(threat_data)
        generated_id = doc_ref[1].id
        db.collection(THREATS_COLLECTION).document(generated_id).update({"id": generated_id})
        threat_data["id"] = generated_id
        print(f"✅ Saved new threat with auto-generated ID: {generated_id}")

    return threat_type

# =====================================
# 🔹 THREAT SEVERITY MAP
# =====================================
def get_severity_for_threat_type(threat_type: str) -> int:
    """Return severity level (1–5) based on threat type."""
    severity_map = {
        "Bomb Threat": 5,
        "Shooting": 5,
        "Robbery": 4,
        "Assault": 4,
        "Theft": 3,
        "Suspicion": 2,
        "Vandalism": 1,
        "Unknown": 2
    }
    return severity_map.get(threat_type, 2)
