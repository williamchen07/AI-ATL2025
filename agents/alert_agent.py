# backend/agents/alert_agent.py
import os
from vertexai.preview import agents
from google.cloud import aiplatform

aiplatform.init(project=os.getenv("PROJECT_ID"), location="us-central1")

class AlertAgent:
    """Generates concise, actionable safety alerts for users."""

    def __init__(self):
        self.agent = agents.ReasoningAgent(
            model="gemini-1.5-pro",
            system_instruction=(
                "You are a public safety assistant AI that generates short, calm, "
                "actionable safety alerts based on threat level."
            )
        )

    def generate_alert(self, threat_level: str, threat_context: str):
        """
        Returns: {"alert_message": str}
        Example: "High threat near Main Street. Take shelter immediately and avoid windows."
        """
        prompt = f"Threat level: {threat_level}. Situation: {threat_context}. Generate a 2–3 sentence safety instruction."
        response = self.agent.query(input=prompt)
        return {"alert_message": response.text}
