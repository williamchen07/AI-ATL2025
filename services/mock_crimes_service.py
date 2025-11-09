# services/mock_crimes_service.py
import random
import uuid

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

THREAT_TYPES = ["Shooting", "Theft", "Suspicion", "Other"]

# Optional: neighborhood-specific descriptions
NEIGHBORHOOD_DESCRIPTIONS = {
    "Downtown": [
        "Suspicious activity reported in Downtown",
        "Theft reported in Downtown",
        "Shooting reported near City Hall"
    ],
    "Midtown": [
        "Suspicious behavior observed in Midtown",
        "Theft reported near Arts Center",
        "Vandalism reported in Midtown"
    ],
    "Buckhead": [
        "Shooting reported in Buckhead",
        "Theft reported in Buckhead Mall",
        "Suspicious vehicle in Buckhead"
    ],
    "West End": [
        "Suspicious activity reported in West End",
        "Theft reported in West End",
        "Vandalism reported in West End"
    ],
    "Old Fourth Ward": [
        "Suspicious activity reported in Old Fourth Ward",
        "Theft reported in Old Fourth Ward",
        "Shooting reported in Old Fourth Ward"
    ],
    "East Atlanta Village": [
        "Suspicious activity reported in East Atlanta Village",
        "Theft reported in East Atlanta Village",
        "Vandalism reported in East Atlanta Village"
    ],
    "Virginia-Highland": [
        "Suspicious activity reported in Virginia-Highland",
        "Theft reported in Virginia-Highland",
        "Shooting reported in Virginia-Highland"
    ],
}

# Map threat types to severity ranges
THREAT_SEVERITY_MAP = {
    "Shooting": (4, 5),
    "Theft": (2, 3),
    "Suspicion": (2, 2),
    "Other": (1, 1),
}

# Generate mock crimes
def generate_mock_crimes(count=5):
    crimes = []
    neighborhoods = random.sample(ATL_NEIGHBORHOODS, count)  # ensure unique neighborhoods

    for neighborhood in neighborhoods:
        threat_type = random.choice(THREAT_TYPES)

        # Assign severity based on type
        if threat_type == "Shooting":
            severity = random.randint(4, 5)
        elif threat_type == "Theft":
            severity = random.randint(2, 3)
        elif threat_type == "Suspicion":
            severity = 2
        else:  # Other
            severity = 1

        # Pick a description for the neighborhood
        description = random.choice(
            NEIGHBORHOOD_DESCRIPTIONS.get(
                neighborhood["name"], [f"{threat_type} reported in {neighborhood['name']}"]
            )
        )

        # Randomize location inside neighborhood bounding box
        lat = float(
            neighborhood["lat"] + random.uniform(-neighborhood["lat_delta"], neighborhood["lat_delta"])
        )
        lon = float(
            neighborhood["lon"] + random.uniform(-neighborhood["lon_delta"], neighborhood["lon_delta"])
        )

        crime = {
            "id": str(uuid.uuid4()),
            "text": description,
            "neighborhood": neighborhood["name"],
            "lat": lat,
            "lon": lon,
            "type": threat_type,
            "severity": severity,
            "source": "MockCrimeService",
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
