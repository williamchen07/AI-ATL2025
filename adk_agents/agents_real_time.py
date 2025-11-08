# adk_agents/agents_real_time.py
from .local_adk import CodeExecutionAgent
from .tools_real_time import (
    fetch_rss_tool,
    fetch_police_tool,
    fetch_newsapi_tool,
    fetch_all_tool,
    save_and_classify_tool
)

# ---- Real-Time Threat Monitor Agent ----
real_time_threat_agent = CodeExecutionAgent(
    name="Real-Time Threat Monitor",
    description="Fetches, classifies, and saves real-time events from RSS, Police, NewsAPI.",
    tools=[fetch_rss_tool, fetch_police_tool, fetch_newsapi_tool, fetch_all_tool, save_and_classify_tool],
)
