# routes/evacuation_routes.py
from fastapi import APIRouter
from services.safe_zones import get_nearest_safe_zone
from routes.threat_routes import detect_city_from_ip
from services.routes_service import compute_route_with_threats
from google.cloud import firestore
from geopy.distance import geodesic  # to calculate distance between points

router = APIRouter()

# Firestore client (make sure GOOGLE_APPLICATION_CREDENTIALS is set)
db = firestore.Client()

def fetch_nearby_threats(user_lat, user_lon, radius_km=5):
    """
    Fetch threats from Firestore within radius_km of the user location.
    """
    threats_ref = db.collection("threats")
    docs = threats_ref.stream()

    nearby_threats = []
    for doc in docs:
        threat = doc.to_dict()
        threat_lat = threat.get("lat")
        threat_lon = threat.get("lon")
        if threat_lat is not None and threat_lon is not None:
            distance = geodesic((user_lat, user_lon), (threat_lat, threat_lon)).km
            if distance <= radius_km:
                threat["distance_km"] = distance
                nearby_threats.append(threat)
    return nearby_threats


@router.get("/compute-route")
def compute_evacuation_route():
    # Step 1: Detect city or location (could be IP-based)
    city = detect_city_from_ip()
    print(f"🌍 Detected city: {city}")

    # Step 2: Get user location
    from utils.location import get_current_location
    user_lat, user_lon = get_current_location()
    print(f"📍 Current user location: lat={user_lat}, lon={user_lon}")

    # Step 3: Find nearest safe zone
    nearest_safe_zone = get_nearest_safe_zone(user_lat, user_lon)
    print(f"🏥 Nearest safe zone: {nearest_safe_zone}")

    # Step 4: Fetch nearby threats
    nearby_threats = fetch_nearby_threats(user_lat, user_lon)
    print(f"⚠️ Nearby threats ({len(nearby_threats)}): {nearby_threats}")

    # Step 5: Compute route considering threats (mock for now)
    route_info = compute_route_with_threats(user_lat, user_lon, nearest_safe_zone, threats=nearby_threats)

    return {
        "safe_zone": nearest_safe_zone,
        "threats_nearby": nearby_threats,
        "route": route_info
    }
