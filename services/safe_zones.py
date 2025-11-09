# services/safe_zones.py
from math import radians, cos, sin, asin, sqrt

SAFE_ZONES = [
    {"name": "GT Police Station - Georgia Tech", "lat": 33.7811, "lon": -84.4037, "type": "Police Station"},
    {"name": "Emory Hospital - Midtown", "lat": 33.76867, "lon": -84.38688, "type": "Hospital"},
    {"name": "Fire Station - Buckhead", "lat": 33.8465, "lon": -84.3620, "type": "Public"},

]

def haversine(lat1, lon1, lat2, lon2):
    """Calculate distance in km between two lat/lon points"""
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    km = 6371 * c
    return km

def find_nearby_safe_zones(lat, lon, radius_km=3):
    """Return all safe zones within radius (km)"""
    nearby = []
    for zone in SAFE_ZONES:
        distance = haversine(lat, lon, zone["lat"], zone["lon"])
        if distance <= radius_km:
            nearby.append({**zone, "distance_km": distance})
    return nearby

def get_nearest_safe_zone(lat, lon):
    """Return the single nearest safe zone"""
    nearest = None
    min_distance = float("inf")
    for zone in SAFE_ZONES:
        distance = haversine(lat, lon, zone["lat"], zone["lon"])
        if distance < min_distance:
            min_distance = distance
            nearest = {**zone, "distance_km": distance}
    return nearest
