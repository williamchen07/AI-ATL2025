# routes/evacuation_routes.py
from fastapi import APIRouter, Query, HTTPException
from services.evacuation_service import generate_safe_route, is_user_in_danger
from services.firebase_service import db
from geopy.distance import geodesic
from google.cloud import firestore

router = APIRouter()

@router.post("/check_danger")
def check_danger_status(
    user_lat: float = Query(..., description="User's current latitude"),
    user_lon: float = Query(..., description="User's current longitude"),
    radius_km: float = Query(10, description="Radius to check for threats (km)")
):
    """
    Check if user is in danger from nearby threats.
    Returns danger status and whether evacuation is recommended.
    """
    try:
        # Fetch nearby threats
        threats_ref = db.collection("threats").order_by(
            "timestamp", 
            direction=firestore.Query.DESCENDING
        ).limit(100)
        
        docs = threats_ref.stream()
        user_location = (user_lat, user_lon)
        nearby_threats = []
        
        for doc in docs:
            data = doc.to_dict()
            threat_lat = data.get("lat")
            threat_lon = data.get("lon")
            
            if threat_lat is not None and threat_lon is not None:
                distance = geodesic(user_location, (threat_lat, threat_lon)).km
                
                if distance <= radius_km:
                    nearby_threats.append({
                        "id": doc.id,
                        "lat": threat_lat,
                        "lon": threat_lon,
                        "type": data.get("type", "Unknown"),
                        "severity": data.get("severity", 1),
                        "text": data.get("text", ""),
                        "distance_km": round(distance, 2),
                        "neighborhood": data.get("neighborhood")
                    })
        
        # Sort by severity
        nearby_threats.sort(key=lambda x: x["severity"], reverse=True)
        
        # Check danger status
        danger_status = is_user_in_danger(user_lat, user_lon, nearby_threats)
        
        return {
            "status": "success",
            "in_danger": danger_status["in_danger"],
            "danger_level": danger_status["danger_level"],
            "nearest_threat": danger_status["nearest_threat"],
            "distance_to_threat_km": danger_status["distance_km"],
            "threats_nearby": len(nearby_threats),
            "high_severity_threats": len([t for t in nearby_threats if t["severity"] >= 4]),
            "evacuation_recommended": danger_status["in_danger"]
        }
        
    except Exception as e:
        print(f"❌ Error checking danger: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate_route")
def generate_evacuation_route(
    user_lat: float = Query(..., description="User's current latitude"),
    user_lon: float = Query(..., description="User's current longitude"),
    radius_km: float = Query(10, description="Radius to check for threats (km)"),
    force: bool = Query(False, description="Force route generation even if not in danger")
):
    """
    Generate an AI-powered evacuation route that follows real roads.
    Only generates route if user is in danger (unless force=True).
    """
    
    try:
        # Fetch nearby threats from Firestore
        threats_ref = db.collection("threats").order_by(
            "timestamp", 
            direction=firestore.Query.DESCENDING
        ).limit(100)
        
        docs = threats_ref.stream()
        user_location = (user_lat, user_lon)
        nearby_threats = []
        
        for doc in docs:
            data = doc.to_dict()
            threat_lat = data.get("lat")
            threat_lon = data.get("lon")
            
            if threat_lat is not None and threat_lon is not None:
                distance = geodesic(user_location, (threat_lat, threat_lon)).km
                
                if distance <= radius_km:
                    nearby_threats.append({
                        "id": doc.id,
                        "lat": threat_lat,
                        "lon": threat_lon,
                        "type": data.get("type", "Unknown"),
                        "severity": data.get("severity", 1),
                        "text": data.get("text", ""),
                        "distance_km": round(distance, 2),
                        "neighborhood": data.get("neighborhood")
                    })
        
        # Sort by severity (highest first)
        nearby_threats.sort(key=lambda x: x["severity"], reverse=True)
        
        print(f"📍 Found {len(nearby_threats)} threats within {radius_km}km")
        
        # Check if user is in danger
        danger_status = is_user_in_danger(user_lat, user_lon, nearby_threats)
        
        if not danger_status["in_danger"] and not force:
            return {
                "status": "success",
                "in_danger": False,
                "message": "You are not currently in danger. No evacuation needed.",
                "threats_nearby": len(nearby_threats),
                "high_severity_threats": len([t for t in nearby_threats if t["severity"] >= 4]),
                "nearest_threat": danger_status["nearest_threat"],
                "distance_to_threat_km": danger_status["distance_km"],
                "route": None
            }
        
        # User is in danger - generate evacuation route
        print(f"🚨 User is in danger! Generating evacuation route...")
        print(f"   Danger level: {danger_status['danger_level']}")
        print(f"   Distance to nearest threat: {danger_status['distance_km']}km")
        
        # Generate safe route using road routing
        result = generate_safe_route(user_lat, user_lon, nearby_threats)
        
        # Check if route passes near high-severity threats
        danger_warnings = []
        for threat in nearby_threats:
            if threat["severity"] >= 4:
                for i, waypoint in enumerate(result["route"]):
                    wp_location = (waypoint["lat"], waypoint["lon"])
                    threat_location = (threat["lat"], threat["lon"])
                    distance = geodesic(wp_location, threat_location).km
                    
                    if distance < 0.5:  # Within 500m
                        danger_warnings.append({
                            "waypoint_index": i,
                            "threat_type": threat["type"],
                            "threat_severity": threat["severity"],
                            "distance_km": round(distance, 2),
                            "warning": f"⚠️ {threat['type']} {int(distance*1000)}m from route"
                        })
        
        # Calculate safety score
        safety_score = calculate_safety_score(result["route"], nearby_threats)
        
        return {
            "status": "success",
            "in_danger": True,
            "danger_level": danger_status["danger_level"],
            "user_location": {"lat": user_lat, "lon": user_lon},
            "threats_detected": len(nearby_threats),
            "nearby_threats": nearby_threats[:10],  # Top 10 most severe
            "safe_zone": result["safe_zone"],
            "route": result["route"],
            "waypoint_count": result["waypoint_count"],
            "total_distance_km": result["total_distance_km"],
            "eta_minutes": result["eta_minutes"],
            "danger_warnings": danger_warnings,
            "route_safety_score": safety_score,
            "uses_roads": result.get("uses_roads", False),
            "fallback_route": result.get("fallback", False)
        }
        
    except Exception as e:
        print(f"❌ Error generating evacuation route: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


def calculate_safety_score(route, threats):
    """
    Calculate a safety score (0-100) for the route based on threat proximity.
    100 = very safe, 0 = very dangerous
    """
    if not threats:
        return 100
    
    # Calculate minimum distance from route to each threat
    min_distances = []
    for threat in threats:
        threat_location = (threat["lat"], threat["lon"])
        route_distances = [
            geodesic((wp["lat"], wp["lon"]), threat_location).km
            for wp in route
        ]
        min_distances.append(min(route_distances) * threat["severity"])
    
    # Average minimum distance (weighted by severity)
    avg_min_distance = sum(min_distances) / len(min_distances)
    
    # Convert to score (0-100)
    # > 2km from threats = 100, < 0.2km = 0
    score = min(100, max(0, (avg_min_distance - 0.2) / 1.8 * 100))
    
    return round(score, 1)


@router.get("/safe_zones")
def get_safe_zones(
    user_lat: float = Query(...),
    user_lon: float = Query(...),
    radius_km: float = Query(10)
):
    """Get all safe zones within radius"""
    from services.safe_zones import find_nearby_safe_zones
    
    zones = find_nearby_safe_zones(user_lat, user_lon, radius_km)
    return {
        "status": "success",
        "safe_zones": zones
    }