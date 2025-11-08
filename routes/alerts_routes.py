from fastapi import APIRouter

# Create a router instance
router = APIRouter()

# Example endpoint
@router.get("/")
def get_alerts():
    return {"alerts": "No alerts yet"}
