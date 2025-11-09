# services/firebase_service.py
import firebase_admin
from firebase_admin import credentials, firestore
import os

# 🔹 FIREBASE INITIALIZATION
THREATS_COLLECTION = "threats"

if not firebase_admin._apps:
    cred_path = os.path.join(os.getcwd(), "version2.json")  # adjust path if needed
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
    """
    Classifies the event text into appropriate threat categories.
    Returns specific threat types, defaults to "Suspicion" instead of "Other"
    """
    text_lower = text.lower()
    
    # Check for bomb threats first (highest priority)
    if any(word in text_lower for word in ["bomb", "explosive", "bombing", "detonation", "device"]):
        return "Bomb Threat"
    
    # Check for shooting
    if any(word in text_lower for word in ["shooting", "gun", "firearm", "shot", "shoot", "gunfire", "gunshot"]):
        return "Shooting"
    
    # Check for robbery (before theft, as it's more specific)
    if any(word in text_lower for word in ["robbery", "armed robbery", "holdup", "stick up", "rob"]):
        return "Robbery"
    
    # Check for assault/violence
    if any(word in text_lower for word in ["assault", "fight", "attack", "violence", "battery", "beating", "stabbing"]):
        return "Assault"
    
    # Check for theft (after robbery)
    if any(word in text_lower for word in ["theft", "stolen", "burglary", "shoplifting", "steal", "break-in", "larceny"]):
        return "Theft"
    
    # Check for vandalism specifically
    if any(word in text_lower for word in ["vandalism", "vandalize", "graffiti", "property damage", "defacement"]):
        return "Vandalism"
    
    # Check for suspicious activity (DEFAULT instead of "Other")
    if any(word in text_lower for word in ["suspicious", "suspect behavior", "loitering", "prowler", "trespassing"]):
        return "Suspicion"
    
    # Default to Suspicion instead of "Other"
    return "Suspicion"

# =====================================
# 🔹 SAVE TO FIRESTORE (FIXED - NO DUPLICATES)
# =====================================
def save_threat(text: str, threat_type: str = "Unknown", lat=None, lon=None, severity=None, neighborhood=None, source=None, threat_id=None):
    """
    Save threat to Firestore with duplicate prevention.
    Uses threat_id if provided (e.g., for Klaus threat), otherwise generates new ID.
    """
    # If threat_type is Unknown, classify it
    if threat_type == "Unknown" or not threat_type:
        threat_type = classify_threat(text)
    
    # If severity is not provided, assign based on threat type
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
    
    # If threat_id provided (e.g., Klaus threat), use it to prevent duplicates
    if threat_id:
        threat_data["id"] = threat_id
        doc_ref = db.collection("threats").document(threat_id)
        
        # Check if already exists
        if doc_ref.get().exists:
            print(f"✓ Threat {threat_id} already exists - skipping duplicate")
            return threat_type
        
        doc_ref.set(threat_data)
        print(f"✅ Saved threat with fixed ID: {threat_id}")
    else:
        # Generate new document with auto-ID
        doc_ref = db.collection("threats").add(threat_data)
        generated_id = doc_ref[1].id
        
        # Update the document with its own ID
        db.collection("threats").document(generated_id).update({"id": generated_id})
        threat_data["id"] = generated_id
        print(f"✅ Saved new threat with auto-generated ID: {generated_id}")
    
    return threat_type

def get_severity_for_threat_type(threat_type: str) -> int:
    """Return severity level (1-5) based on threat type"""
    severity_map = {
        "Bomb Threat": 5,
        "Shooting": 5,
        "Robbery": 4,
        "Assault": 4,
        "Theft": 3,
        "Suspicion": 2,
        "Vandalism": 1,
        "Unknown": 2  # Default to suspicion level
    }
    return severity_map.get(threat_type, 2)