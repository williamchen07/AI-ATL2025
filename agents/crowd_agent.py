# backend/agents/crowd_agent.py
import os
from vertexai.preview import agents
from google.cloud import aiplatform

aiplatform.init(project=os.getenv("PROJECT_ID"), location="us-central1")

class CrowdAgent:
    """Validates and summarizes crowdsourced reports."""

    def __init__(self):
        self.agent = agents.ReasoningAgent(
            model="gemini-1.5-pro",
            system_instruction=(
                "You analyze crowdsourced reports for credibility. "
                "Reject false info, summarize verified incidents, and assign reliability scores."
            )
        )

    def verify_reports(self, reports: list[str]):
        """
        reports: list of user-reported incident strings
        Returns: {"crowd_summary": str}
        """
        prompt = f"Given these reports: {reports}. Summarize credible reports and assign reliability."
        response = self.agent.query(input=prompt)
        return {"crowd_summary": response.text}
