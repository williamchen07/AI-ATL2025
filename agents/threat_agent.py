# backend/agents/threat_agent.py
import os
from vertexai.preview import agents
from google.cloud import aiplatform

aiplatform.init(project=os.getenv("PROJECT_ID"), location="us-central1")

class ThreatAgent:
    """Analyzes incoming data to determine threat level."""

    def __init__(self):
        self.agent = agents.ReasoningAgent(
            model="gemini-1.5-pro",
            system_instruction=(
                "You are a security AI that analyzes live data and determines threat level "
                "(Low, Medium, High). Consider context, source reliability, and recency."
            )
        )

    def analyze_threat(self, data_sources: dict):
        """
        data_sources example:
        {
            'social_media': 'Gunshots heard near Main Street',
            'news_feed': 'Local police responding to incident downtown',
            'emergency_alerts': 'Shelter in place issued for downtown area'
        }
        Returns: {"threat_analysis": str}
        """
        combined_input = "\n".join([f"{k}: {v}" for k, v in data_sources.items()])
        response = self.agent.query(input=f"Analyze this data and assign a threat level: {combined_input}")
        return {"threat_analysis": response.text}
