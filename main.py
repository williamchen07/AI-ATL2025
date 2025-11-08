# main.py
from fastapi import FastAPI
from routes import threat_routes, alerts_routes, evacuation_routes
from routes.threat_routes import process_threats  # import the function directly

app = FastAPI(title="Crime Watch AI")

# Include routers
app.include_router(threat_routes.router, prefix="/threat")
app.include_router(alerts_routes.router, prefix="/alerts")
app.include_router(evacuation_routes.router, prefix="/evacuation")

@app.get("/")
def root():
    return {"message": "Crime Watch AI is running!"}

# Auto-trigger threat processing on startup
@app.on_event("startup")
def auto_process_threats():
    result = process_threats()
    print("Auto-processed threats on startup:", result)
