# services/mock_crimes_service.py
import random
import uuid
from datetime import datetime

# Predefined neighborhoods in Atlanta with approximate bounding box deltas
ATL_NEIGHBORHOODS = [
    {"name": "Downtown", "lat": 33.7490, "lon": -84.3880, "lat_delta": 0.01, "lon_delta": 0.01},
    {"name": "Midtown", "lat": 33.7901, "lon": -84.3879, "lat_delta": 0.01, "lon_delta": 0.01},
    {"name": "Buckhead", "lat": 33.8443, "lon": -84.3733, "lat_delta": 0.01, "lon_delta": 0.01},
    {"name": "West End", "lat": 33.7406, "lon": -84.4199, "lat_delta": 0.01, "lon_delta": 0.01},
    {"name": "Old Fourth Ward", "lat": 33.7621, "lon": -84.3649, "lat_delta": 0.01, "lon_delta": 0.01},
    {"name": "East Atlanta Village", "lat": 33.7403, "lon": -84.3408, "lat_delta": 0.01, "lon_delta": 0.01},
    {"name": "Virginia-Highland", "lat": 33.7766, "lon": -84.3667, "lat_delta": 0.01, "lon_delta": 0.01},
]

# UPDATED: More specific threat types (NO "Other")
THREAT_TYPES = ["Shooting", "Theft", "Robbery", "Assault", "Suspicion", "Vandalism"]

# UPDATED: More realistic neighborhood-specific descriptions with proper threat types
NEIGHBORHOOD_DESCRIPTIONS = {
    "Downtown": [
        ("Shooting reported near City Hall", "Shooting"),
        ("Armed robbery at convenience store", "Robbery"),
        ("Assault reported in parking garage", "Assault"),
        ("Vehicle theft reported on Peachtree St", "Theft"),
    ],
    "Midtown": [
        ("Suspicious behavior observed near Arts Center", "Suspicion"),
        ("Package theft from apartment building", "Theft"),
        ("Vandalism reported at MARTA station", "Vandalism"),
        ("Assault near Piedmont Park", "Assault"),
    ],
    "Buckhead": [
        ("Shooting reported in Buckhead Village", "Shooting"),
        ("Armed robbery at Lenox Square Mall", "Robbery"),
        ("Luxury vehicle theft in parking deck", "Theft"),
        ("Suspicious vehicle circling neighborhood", "Suspicion"),
    ],
    "West End": [
        ("Assault reported on Lee Street", "Assault"),
        ("Theft from parked vehicle", "Theft"),
        ("Vandalism at community center", "Vandalism"),
        ("Suspicious activity near West End Mall", "Suspicion"),
    ],
    "Old Fourth Ward": [
        ("Shooting reported on Boulevard", "Shooting"),
        ("Armed robbery near Ponce City Market", "Robbery"),
        ("Bicycle theft reported", "Theft"),
        ("Suspicious person loitering", "Suspicion"),
    ],
    "East Atlanta Village": [
        ("Assault in EAV parking lot", "Assault"),
        ("Break-in and theft at local business", "Theft"),
        ("Vandalism on Flat Shoals Ave", "Vandalism"),
        ("Shooting reported near Glenwood", "Shooting"),
    ],
    "Virginia-Highland": [
        ("Vehicle theft on Virginia Ave", "Theft"),
        ("Assault reported near Highland Tap", "Assault"),
        ("Suspicious activity in residential area", "Suspicion"),
        ("Shooting near Amsterdam Ave", "Shooting"),
    ],
}

# Map threat types to severity
THREAT_SEVERITY_MAP = {
    "Shooting": 5,
    "Bomb Threat": 5,
    "Robbery": 4,
    "Assault": 4,
    "Theft": 3,
    "Suspicion": 2,
    "Vandalism": 1,
}

# FIXED: Use consistent ID for Klaus bomb threat
KLAUS_THREAT_ID = "klaus-bomb-threat-2025"

def create_klaus_bomb_threat():
    """
    Create a high-severity bomb threat at Klaus Advanced Computing Building, Georgia Tech.
    EXACT ADDRESS: 266 Ferst Dr NW, Atlanta, GA 30332
    COORDINATES: 33.7770° N, 84.3958° W
    """
    return {
        "id": KLAUS_THREAT_ID,  # Fixed ID to prevent duplicates
        "text": "🚨 BOMB THREAT - Klaus Advanced Computing Building - EVACUATE IMMEDIATELY",
        "neighborhood": "Georgia Tech Campus",
        "lat": 33.7770,  # EXACT Klaus Building location
        "lon": -84.3958,  # EXACT Klaus Building location
        "type": "Bomb Threat",
        "severity": 5,  # Maximum severity
        "source": "Georgia Tech Police Department",
        "timestamp": datetime.utcnow().isoformat(),
        "address": "266 Ferst Dr NW, Atlanta, GA 30332"
    }

# Generate mock crimes
def generate_mock_crimes(count=5, include_klaus_threat=True):
    """
    Generate mock crimes across Atlanta neighborhoods.
    Uses realistic crime descriptions with proper threat classifications.
    
    Args:
        count: Number of random crimes to generate
        include_klaus_threat: If True, adds Klaus bomb threat to the list
    """
    crimes = []
    
    # Add Klaus bomb threat first if requested
    if include_klaus_threat:
        klaus_threat = create_klaus_bomb_threat()
        crimes.append(klaus_threat)
        print(f"⚠️ CRITICAL: Added Klaus bomb threat at EXACT location (33.7770, -84.3958)")
    
    # Generate random crimes
    neighborhoods = random.sample(ATL_NEIGHBORHOODS, min(count, len(ATL_NEIGHBORHOODS)))

    for neighborhood in neighborhoods:
        # Pick a description with its appropriate threat type
        description_options = NEIGHBORHOOD_DESCRIPTIONS.get(
            neighborhood["name"], 
            [("Suspicious activity reported", "Suspicion")]
        )
        description_text, threat_type = random.choice(description_options)
        
        # Get severity based on threat type
        severity = THREAT_SEVERITY_MAP.get(threat_type, 2)

        # Randomize location inside neighborhood bounding box
        lat = float(
            neighborhood["lat"] + random.uniform(-neighborhood["lat_delta"], neighborhood["lat_delta"])
        )
        lon = float(
            neighborhood["lon"] + random.uniform(-neighborhood["lon_delta"], neighborhood["lon_delta"])
        )

        crime = {
            "id": str(uuid.uuid4()),
            "text": f"{description_text} in {neighborhood['name']}",
            "neighborhood": neighborhood["name"],
            "lat": lat,
            "lon": lon,
            "type": threat_type,
            "severity": severity,
            "source": "MockCrimeService",
            "timestamp": datetime.utcnow().isoformat()
        }
        crimes.append(crime)

    return crimes


# Save generated mock crimes to Firestore
def save_mock_crimes_to_firestore(db, crimes, collection_name="threats"):
    """
    Save mock crimes to Firestore with proper error handling and duplicate prevention.
    Uses document ID to prevent duplicates (especially for Klaus threat).
    """
    saved_count = 0
    for crime in crimes:
        try:
            # Use the crime's ID as the document ID for consistency
            doc_id = crime["id"]
            
            # Check if Klaus threat already exists
            if doc_id == KLAUS_THREAT_ID:
                existing = db.collection(collection_name).document(KLAUS_THREAT_ID).get()
                if existing.exists:
                    print(f"✓ Klaus bomb threat already exists in database - skipping duplicate")
                    saved_count += 1
                    continue
            
            # Use set() instead of add() with document ID to prevent duplicates
            db.collection(collection_name).document(doc_id).set(crime)
            
            if crime.get("type") == "Bomb Threat":
                print(f"🚨 CRITICAL THREAT SAVED: {crime['text'][:60]}... at ({crime['lat']}, {crime['lon']}) (Severity: {crime['severity']})")
            else:
                print(f"✅ Saved mock crime: {crime['type']} - {crime['text'][:50]}... (Severity: {crime['severity']})")
            
            saved_count += 1
        except Exception as e:
            print(f"❌ Error saving mock crime {crime['id']}: {e}")
    
    print(f"📊 Successfully saved {saved_count}/{len(crimes)} mock crimes to Firestore")
    return saved_count