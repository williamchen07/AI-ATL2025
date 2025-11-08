# services/mock_crimes_service.py
import random
import uuid

# Predefined neighborhoods in Atlanta
ATL_NEIGHBORHOODS = [
    {"name": "Downtown", "lat": 33.7490, "lon": -84.3880},
    {"name": "Midtown", "lat": 33.7901, "lon": -84.3879},
    {"name": "Buckhead", "lat": 33.8443, "lon": -84.3733},
    {"name": "West End", "lat": 33.7406, "lon": -84.4199},
    {"name": "Old Fourth Ward", "lat": 33.7621, "lon": -84.3649},
    {"name": "East Atlanta Village", "lat": 33.7403, "lon": -84.3408},
    {"name": "Virginia-Highland", "lat": 33.7766, "lon": -84.3667},
]

THREAT_TYPES = ["Shooting", "Theft", "Suspicion", "Other"]
SEVERITY_LEVELS = ["Low", "Medium", "High"]

# Generate mock crimes
def generate_mock_crimes(count=20):
    crimes = []
    for _ in range(count):
        neighborhood = random.choice(ATL_NEIGHBORHOODS)
        threat_type = random.choice(THREAT_TYPES)
        severity = random.choices(
            SEVERITY_LEVELS, weights=[0.5, 0.3, 0.2]
        )[0]  # Low more common, High less common
        crime = {
            "id": str(uuid.uuid4()),
            "text": f"{threat_type} reported in {neighborhood['name']}",
            "neighborhood": neighborhood["name"],
            "lat": neighborhood["lat"] + random.uniform(-0.001, 0.001),
            "lon": neighborhood["lon"] + random.uniform(-0.001, 0.001),
            "type": threat_type,
            "severity": severity,
            "source": "MockCrimeService"
        }
        crimes.append(crime)
    return crimes

# Save generated mock crimes to Firestore
def save_mock_crimes_to_firestore(db, crimes, collection_name="threats"):
    for crime in crimes:
        try:
            db.collection(collection_name).document(crime["id"]).set(crime)
            print(f"✅ Saved mock crime: {crime['text']} ({crime['severity']})")
        except Exception as e:
            print(f"❌ Error saving mock crime {crime['id']}: {e}")
