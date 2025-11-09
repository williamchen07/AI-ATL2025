# main.py
from fastapi import FastAPI
from routes import threat_routes, alerts_routes, evacuation_routes
from routes.evacuation_routes import router as evacuation_router
from routes.threat_routes import process_threats
from services.routes_service import compute_route_with_threats
from services.safe_zones import get_nearest_safe_zone
from utils.location import get_current_location


app = FastAPI(title="Crime Watch AI")

# Include routers
app.include_router(threat_routes.router, prefix="/threat")
app.include_router(alerts_routes.router, prefix="/alerts")
app.include_router(evacuation_router, prefix="/evacuation")


@app.get("/")
def root():
    return {"message": "Crime Watch AI is running!"}


@app.get("/current-location")
def current_location():
    lat, lon = get_current_location()
    return {"lat": lat, "lon": lon}

# Auto-trigger threat processing on startup
@app.on_event("startup")
def auto_process_threats():
    result = process_threats()
    print("Auto-processed threats on startup:", result)

    # After threats are processed, automatically compute evacuation route
    try:
        from utils.location import get_current_location
        user_lat, user_lon = get_current_location()
        nearest_safe_zone = get_nearest_safe_zone(user_lat, user_lon)

        # Fetch threats from Firestore
        from routes.evacuation_routes import fetch_nearby_threats
        nearby_threats = fetch_nearby_threats(user_lat, user_lon)

        route_info = compute_route_with_threats(
            user_lat,
            user_lon,
            nearest_safe_zone,
            threats=nearby_threats
        )

        print("\n🚨 Auto-computed evacuation route:")
        print({
            "safe_zone": nearest_safe_zone,
            "threats_nearby": nearby_threats,
            "route": route_info
        })
    except Exception as e:
        print("❌ Error auto-computing evacuation route:", e)
