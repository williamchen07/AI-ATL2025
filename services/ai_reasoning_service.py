from vertexai.preview import agents
from google.cloud import aiplatform


## Temp
def create_threat_agent():
    """Example agent using Google ADK"""
    aiplatform.init(project="your-project-id", location="us-central1")

    agent = agents.ReasoningAgent(
        model="gemini-1.5-pro",
        system_instruction="You are a threat analysis AI. Evaluate danger and give actionable safety guidance."
    )

    return agent

def analyze_threat(input_text):
    agent = create_threat_agent()
    response = agent.chat(user_message=input_text)
    return response
