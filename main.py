# main.py
from fastapi import FastAPI
from routes import threat_routes, alerts_routes, evacuation_routes
from routes.evacuation_routes import router as evacuation_router
from routes.threat_routes import process_threats

app = FastAPI(title="Crime Watch AI")

# Include routers
app.include_router(threat_routes.router, prefix="/threat")
app.include_router(alerts_routes.router, prefix="/alerts")
app.include_router(evacuation_router, prefix="/evacuation", tags=["evacuation"])

@app.get("/")
def root():
    return {"message": "Crime Watch AI is running!"}

@app.get("/current-location")
def current_location():
    from utils.location import get_current_location
    lat, lon = get_current_location()
    return {"lat": lat, "lon": lon}

# Auto-trigger threat processing on startup ONLY
# Does NOT generate evacuation routes automatically
@app.on_event("startup")
def auto_process_threats():
    print("\n" + "="*60)
    print("🚀 STARTING CRIME WATCH AI BACKEND")
    print("="*60)
    
    result = process_threats()
    print("\n✅ Auto-processed threats on startup")
    print(f"   Total events saved: {result.get('saved_count', 0)}")
    print(f"   Klaus threat included: {result.get('klaus_threat_included', False)}")
    
    print("\n📋 API Endpoints Available:")
    print("   POST /threat/process - Process and save threats")
    print("   GET  /threat/fetch_recent - Fetch threats near location")
    print("   POST /evacuation/check_danger - Check danger status")
    print("   POST /evacuation/generate_route - Generate evacuation route (MANUAL)")
    print("="*60 + "\n")