from fastapi import FastAPI
from routes import alerts_routes, evacuation_routes, threat_routes

app = FastAPI()

app.include_router(alerts_routes.router, prefix="/alerts")
app.include_router(evacuation_routes.router, prefix="/evacuation")
app.include_router(threat_routes.router, prefix="/threat")

@app.get("/")
def root():
    return {"message": "Crime Watch API Running"}
