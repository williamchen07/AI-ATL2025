# services/route_service.py
from math import radians, cos, sin, asin, sqrt
from typing import List, Dict

# ---- Haversine distance calculation ----
def haversine(lat1, lon1, lat2, lon2):
    """
    Returns distance in miles between two lat/lon points
    """
    R = 3958.8  # Radius of Earth in miles
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = sin(dlat/2)**2 + cos(lat1)*cos(lat2)*sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    return R * c

# ---- Threat-aware route computation ----
def compute_route_with_threats(start_lat, start_lon, safe_zone, threats: List[Dict]):
    """
    Compute a simple route (mock) to safe zone and flag if high-severity threats are nearby.
    """
    # Basic mock route: start -> midpoint -> safe zone
    midpoint_lat = (start_lat + safe_zone["lat"]) / 2
    midpoint_lon = (start_lon + safe_zone["lon"]) / 2

    route_points = [
        {"lat": start_lat, "lon": start_lon},
        {"lat": midpoint_lat, "lon": midpoint_lon},
        {"lat": safe_zone["lat"], "lon": safe_zone["lon"]},
    ]

    # Check threats within 0.5 miles of route points and high severity
    danger_zones = []
    for threat in threats:
        if threat.get("severity", 1) >= 4:  # only high-severity threats
            t_lat = threat.get("lat")
            t_lon = threat.get("lon")
            if t_lat and t_lon:
                for point in route_points:
                    distance = haversine(point["lat"], point["lon"], t_lat, t_lon)
                    if distance <= 0.5:
                        danger_zones.append({
                            "threat": threat,
                            "near_point": point,
                            "distance_miles": distance
                        })

    return {
        "route": route_points,
        "eta_minutes": 8,
        "notes": "Mock route computed with threat awareness",
        "danger_zones": danger_zones
    }

