# backend/agents/evacuation_agent.py
import os
from vertexai.preview import agents
from google.cloud import aiplatform

aiplatform.init(project=os.getenv("PROJECT_ID"), location="us-central1")

class EvacuationAgent:
    """Plans safest route from user to safe zones avoiding threats."""

    def __init__(self):
        self.agent = agents.ReasoningAgent(
            model="gemini-1.5-pro",
            system_instruction=(
                "You are an evacuation strategist AI. Plan the safest evacuation route "
                "from a user's current location to a given safe zone. Avoid high-risk areas."
            )
        )

    def plan_route(self, user_location: dict, safe_zone: dict, known_threats: str):
        """
        user_location: {"lat": float, "lng": float}
        safe_zone: {"name": str, "lat": float, "lng": float}
        known_threats: description string
        Returns: {"route_plan": str} (text from ADK)
        """
        prompt = (
            f"User at {user_location}. Destination: {safe_zone}. "
            f"Known threats: {known_threats}. Suggest safest route and reasoning."
        )
        response = self.agent.query(input=prompt)
        return {"route_plan": response.text}
