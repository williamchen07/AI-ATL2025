# services/evacuation_service.py
import os
import json
import requests
from dotenv import load_dotenv
from services.safe_zones import get_nearest_safe_zone
from geopy.distance import geodesic

load_dotenv()

OPENROUTESERVICE_API_KEY = os.getenv("OPENROUTESERVICE_API_KEY")

# Walking speed for evacuation time calculation
WALKING_SPEED_KMH = 5.0  # Average walking speed: 5 km/h

def calculate_route_distance(route):
    """
    Calculate total distance along the route path in km.
    Sums up distances between consecutive waypoints.
    """
    if not route or len(route) < 2:
        return 0.0
    
    total_distance = 0.0
    for i in range(len(route) - 1):
        start = (route[i]["lat"], route[i]["lon"])
        end = (route[i+1]["lat"], route[i+1]["lon"])
        segment_distance = geodesic(start, end).km
        total_distance += segment_distance
    
    return total_distance


def get_road_route(start_lat, start_lon, end_lat, end_lon, avoid_points=None):
    """
    Get a route following actual roads using OpenRouteService API.
    Uses FOOT-WALKING profile for evacuation routes.
    Avoids high-severity threats by creating avoidance polygons.
    
    Args:
        start_lat, start_lon: Starting coordinates
        end_lat, end_lon: Destination coordinates
        avoid_points: List of threat coordinates to avoid [(lat, lon, severity), ...]
    
    Returns:
        Dict with route, distance, duration, or None if API fails
    """
    if not OPENROUTESERVICE_API_KEY:
        print("⚠️ No OpenRouteService API key found. Using direct route.")
        return None
    
    try:
        # Use FOOT-WALKING profile for evacuation
        url = "https://api.openrouteservice.org/v2/directions/foot-walking/geojson"
        
        headers = {
            "Authorization": OPENROUTESERVICE_API_KEY,
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "application/json, application/geo+json"
        }
        
        # Format: [lon, lat] (OpenRouteService uses lon,lat order!)
        coordinates = [
            [start_lon, start_lat],
            [end_lon, end_lat]
        ]
        
        body = {
            "coordinates": coordinates,
            "preference": "shortest",  # Shortest walking route
            "units": "km",
            "geometry": True,
            "instructions": False,
            "elevation": False
        }
        
        # Add avoidance polygons for high-severity threats (severity >= 4)
        if avoid_points and len(avoid_points) > 0:
            avoid_polygons_list = []
            for threat_data in avoid_points[:5]:  # Limit to 5 threats to avoid API limits
                if len(threat_data) >= 3:
                    lat, lon, severity = threat_data[0], threat_data[1], threat_data[2]
                else:
                    lat, lon = threat_data[0], threat_data[1]
                    severity = 5
                
                # Only avoid high-severity threats (4-5)
                if severity >= 4:
                    # Create avoidance polygon based on severity
                    # Bomb threats get larger avoidance radius
                    radius = 0.008 if severity >= 5 else 0.005  # ~800m for bombs, ~500m for others
                    polygon = [
                        [lon - radius, lat - radius],
                        [lon + radius, lat - radius],
                        [lon + radius, lat + radius],
                        [lon - radius, lat + radius],
                        [lon - radius, lat - radius]
                    ]
                    avoid_polygons_list.append([polygon])
            
            if avoid_polygons_list:
                body["options"] = {
                    "avoid_polygons": {
                        "type": "MultiPolygon",
                        "coordinates": avoid_polygons_list
                    }
                }
                print(f"🚫 Avoiding {len(avoid_polygons_list)} high-severity threat zones")
        
        print(f"🚶 Calling OpenRouteService API for WALKING route...")
        print(f"   Start: ({start_lat:.4f}, {start_lon:.4f})")
        print(f"   End: ({end_lat:.4f}, {end_lon:.4f})")
        
        response = requests.post(url, json=body, headers=headers, timeout=20)
        
        if response.status_code == 200:
            data = response.json()
            
            # Extract coordinates from GeoJSON response
            if "features" in data and len(data["features"]) > 0:
                feature = data["features"][0]
                geometry = feature.get("geometry", {})
                coordinates_list = geometry.get("coordinates", [])
                
                # Convert from [lon, lat] to [lat, lon] and sample waypoints
                route = []
                # Sample more points for smoother, more detailed route following
                step = max(1, len(coordinates_list) // 50)  # Get ~50 waypoints for detailed route
                
                for i in range(0, len(coordinates_list), step):
                    lon, lat = coordinates_list[i]
                    route.append({"lat": lat, "lon": lon})
                
                # Always include destination
                lon, lat = coordinates_list[-1]
                if route[-1] != {"lat": lat, "lon": lon}:
                    route.append({"lat": lat, "lon": lon})
                
                # Calculate ACTUAL distance along the route path
                distance_km = calculate_route_distance(route)
                
                # Get duration from properties (OpenRouteService provides walking time)
                properties = feature.get("properties", {})
                summary = properties.get("summary", {})
                duration_seconds = summary.get("duration", 0)
                duration_min = max(5, int(duration_seconds / 60))  # At least 5 minutes
                
                print(f"✅ Got ROAD-FOLLOWING route: {len(route)} waypoints, {distance_km:.1f}km, ~{duration_min}min walking")
                
                return {
                    "route": route,
                    "distance_km": distance_km,
                    "duration_minutes": duration_min,
                    "uses_roads": True
                }
            else:
                print(f"⚠️ No route features found in response")
        else:
            print(f"⚠️ OpenRouteService error: {response.status_code}")
            print(f"Response: {response.text[:500]}")
            
    except Exception as e:
        print(f"⚠️ Road routing failed: {e}")
        import traceback
        traceback.print_exc()
    
    return None


def generate_safe_route(user_lat, user_lon, threats):
    """
    Generates an evacuation route that follows actual roads and avoids threats.
    Uses WALKING speed for time estimates.
    
    Args:
        user_lat, user_lon: User's current location
        threats: List of threat objects with lat, lon, severity, type
    
    Returns: 
        Dict with safe_zone info, route waypoints, and safety metrics
    """
    safe_zone = get_nearest_safe_zone(user_lat, user_lon)
    
    print(f"\n🎯 Generating evacuation route:")
    print(f"   From: ({user_lat:.4f}, {user_lon:.4f})")
    print(f"   To: {safe_zone['name']} at ({safe_zone['lat']:.4f}, {safe_zone['lon']:.4f})")
    print(f"   Threats to consider: {len(threats)}")
    
    # Filter to only consider MockCrimeService threats (same as frontend)
    mock_threats = [
        t for t in threats 
        if t.get("source") in ["MockCrimeService", "Georgia Tech Police Department"]
    ]
    
    print(f"   Mock threats (same as shown on map): {len(mock_threats)}")
    
    # Identify high-severity threats to avoid (severity >= 4)
    high_severity_threats = [
        (t["lat"], t["lon"], t.get("severity", 1)) 
        for t in mock_threats 
        if t.get("severity", 1) >= 4
    ]
    
    print(f"   High-severity threats to avoid: {len(high_severity_threats)}")
    
    # Try to get road-based WALKING route with threat avoidance
    road_route_result = get_road_route(
        user_lat, user_lon,
        safe_zone["lat"], safe_zone["lon"],
        avoid_points=high_severity_threats
    )
    
    if road_route_result:
        route = road_route_result["route"]
        distance_km = road_route_result["distance_km"]
        duration_minutes = road_route_result["duration_minutes"]
        uses_roads = True
        print("✅ Using road-following route from OpenRouteService (WALKING)")
    else:
        # Fallback: Simple direct route with walking speed
        print("🔄 Using fallback: direct route")
        route = [
            {"lat": user_lat, "lon": user_lon},
            {"lat": safe_zone["lat"], "lon": safe_zone["lon"]}
        ]
        
        # Calculate distance along the path (even if it's just 2 points)
        distance_km = calculate_route_distance(route)
        
        # Calculate walking time: distance / walking_speed * 60 minutes
        duration_minutes = max(5, int((distance_km / WALKING_SPEED_KMH) * 60))
        uses_roads = False
    
    print(f"📏 Total route distance: {distance_km:.2f}km")
    print(f"⏱️ Estimated walking time: {duration_minutes}min")
    
    return {
        "safe_zone": safe_zone,
        "route": route,
        "waypoint_count": len(route),
        "total_distance_km": round(distance_km, 2),
        "eta_minutes": duration_minutes,
        "uses_roads": uses_roads,
        "fallback": not uses_roads
    }


def is_user_in_danger(user_lat, user_lon, threats, danger_radius_km=2.0):
    """
    Check if user is within danger zone of any high-severity threat.
    Only considers MockCrimeService threats (same as frontend).
    
    Args:
        user_lat, user_lon: User's location
        threats: List of threat objects
        danger_radius_km: Distance threshold for danger (default 2km)
    
    Returns:
        Dict with in_danger (bool), nearest_threat, distance_km, danger_level
    """
    user_location = (user_lat, user_lon)
    
    # Filter to only mock threats (same as frontend)
    mock_threats = [
        t for t in threats 
        if t.get("source") in ["MockCrimeService", "Georgia Tech Police Department"]
    ]
    
    nearest_threat = None
    min_distance = float('inf')
    
    for threat in mock_threats:
        threat_location = (threat["lat"], threat["lon"])
        distance = geodesic(user_location, threat_location).km
        
        if distance < min_distance:
            min_distance = distance
            nearest_threat = threat
    
    if min_distance == float('inf'):
        return {
            "in_danger": False,
            "nearest_threat": None,
            "distance_km": None,
            "danger_level": "safe"
        }
    
    severity = nearest_threat.get("severity", 1) if nearest_threat else 1
    in_danger = min_distance <= danger_radius_km and severity >= 4
    
    if min_distance < 0.5 and severity >= 4:
        danger_level = "critical"
    elif min_distance < 1.0 and severity >= 3:
        danger_level = "high"
    elif min_distance < danger_radius_km:
        danger_level = "moderate"
    else:
        danger_level = "safe"
        in_danger = False
    
    return {
        "in_danger": in_danger,
        "nearest_threat": nearest_threat,
        "distance_km": round(min_distance, 2),
        "danger_level": danger_level
    }