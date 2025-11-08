from vertexai.preview.vision_models import Image
from vertexai.preview.generative_models import GenerativeModel
from .local_adk import CodeExecutionAgent, FunctionTool
from .tools import (
    fetch_local_tool,
    mock_crimes_tool,
    classify_tool,
    save_threat_tool,
    optimize_route_tool,
    find_safe_zones_tool,
)

# ---- Threat Monitoring Agent ----
threat_monitor_agent = CodeExecutionAgent(
    name="Threat Monitor Agent",
    description="Analyzes live or simulated threats and categorizes them.",
    tools=[fetch_local_tool, mock_crimes_tool, classify_tool, save_threat_tool],
)

# ---- Safe Zone Agent ----
safe_zone_agent = CodeExecutionAgent(
    name="Safe Zone Agent",
    description="Finds nearby safe zones and secure shelters based on user location.",
    tools=[find_safe_zones_tool],
)

# ---- Route Planner Agent ----
route_planner_agent = CodeExecutionAgent(
    name="Route Planner Agent",
    description="Computes optimized routes to safe zones and evacuation paths.",
    tools=[optimize_route_tool],
)

# Optional test print (won’t run unless file executed directly)
if __name__ == "__main__":
    print("Agents loaded successfully:")
    print(" - Threat Monitor Agent")
    print(" - Safe Zone Agent")
    print(" - Route Planner Agent")
