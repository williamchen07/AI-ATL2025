from google.cloud import aiplatform
import os

aiplatform.init(
    project=os.getenv("PROJECT_ID"),
    location="us-central1"
)

# services/ai_reasoning_service.py
def analyze_threat(text: str) -> str:
    """Mock threat categorization for testing."""
    if "gun" in text.lower():
        return "Violent"
    elif "fire" in text.lower():
        return "Fire"
    elif "protest" in text.lower():
        return "Crowd"
    else:
        return "Suspicious"
