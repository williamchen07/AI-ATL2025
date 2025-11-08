# backend/agents/safe_zone_agent.py
import os
from vertexai.preview import agents
from google.cloud import aiplatform

aiplatform.init(project=os.getenv("PROJECT_ID"), location="us-central1")

class SafeZoneAgent:
    """Identifies nearby safe zones and ranks them based on safety."""

    def __init__(self):
        self.agent = agents.ReasoningAgent(
            model="gemini-1.5-pro",
            system_instruction=(
                "You are an emergency planner AI that identifies the safest nearby zones "
                "for evacuation. Consider proximity, type, capacity, and threat context."
            )
        )

    def find_safe_zones(self, user_location: dict, threat_description: str):
        """
        user_location example: {"lat": 37.77, "lng": -122.42}
        threat_description: string description of threat
        Returns: {"safe_zones": str} (text from ADK with top 3 safe zones)
        """
        prompt = (
            f"User is at {user_location}. Current threat: {threat_description}. "
            "List 3 nearest safe zones (police, hospital, shelter) with reasoning and a safety score (0-10)."
        )
        response = self.agent.query(input=prompt)
        return {"safe_zones": response.text}
