# services/evacuation_service.py
from services.safe_zones import get_nearest_safe_zone, SAFE_ZONES
from services.routes_service import compute_route_with_threats
import google.generativeai as genai
from dotenv import load_dotenv
load_dotenv()
import os
api_key = os.getenv('GOOGLE_API_KEY')

genai.configure(api_key=api_key)  # replace with your key

def generate_safe_route(user_lat, user_lon, threats):
    """
    Uses Gemini to suggest safest route to nearest safe zone.
    Returns a list of route steps or coordinates.
    """
    # Get nearest safe zone
    safe_zone = get_nearest_safe_zone(user_lat, user_lon)

    # Prepare prompt for Gemini
    prompt = f"""
    User is at latitude {user_lat}, longitude {user_lon}.
    Threats detected nearby: {threats}.
    Nearest safe zone: {safe_zone}.
    Suggest a safe evacuation route step-by-step avoiding the threats.
    Format output as JSON: list of lat/lon coordinates or street instructions.
    """

    response = genai.chat.create(
        model="chat-bison-001",
        messages=[{"author": "user", "content": "Find evacuation route from LAT,LON"}]
    )
    
    try:
        import json
        route = json.loads(response.text)
    except Exception:
        # fallback: return just the safe zone coordinate
        route = [{"lat": safe_zone["lat"], "lon": safe_zone["lon"]}]

    return {
        "safe_zone": safe_zone,
        "route": route
    }
