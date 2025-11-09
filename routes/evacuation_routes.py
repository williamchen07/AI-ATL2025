from fastapi import APIRouter, Query
from services.evacuation_service import generate_safe_route
from services.safe_zones import get_nearest_safe_zone
from services.routes_service import compute_route_with_threats
from google.cloud import firestore
from geopy.distance import geodesic

router = APIRouter()
db = firestore.Client()

def fetch_nearby_threats(user_lat, user_lon, radius_km=5):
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

@router.get("/compute-evacuation-route")
def compute_evacuation_route(lat: float = Query(...), lon: float = Query(...)):
    user_lat, user_lon = lat, lon
    nearby_threats = fetch_nearby_threats(user_lat, user_lon)

    route_info = generate_safe_route(user_lat, user_lon, nearby_threats)
    return route_info
