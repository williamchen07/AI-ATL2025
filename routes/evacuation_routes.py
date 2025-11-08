from fastapi import APIRouter

router = APIRouter()

@router.get("/")
def get_routes():
    return {"routes": "Evacuation routes will be calculated here"}
