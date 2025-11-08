from fastapi import APIRouter
from services.ai_reasoning_service import analyze_threat

router = APIRouter()

@router.post("/analyze")
def analyze_threat_endpoint(input_text: str):
    result = analyze_threat(input_text)
    return {"threat_analysis": result}
