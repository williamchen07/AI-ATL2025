# adk_agents/tools_real_time.py
from .local_adk import FunctionTool
from services.data_source_service import (
    fetch_local_rss_feeds,
    fetch_police_feed,
    fetch_newsapi_events,
    fetch_all_real_events,
)
from services.ai_reasoning_service import analyze_threat
from services.firebase_service import save_threat

# ---- Properly named fetch functions ----
def fetch_rss(city: str = None):
    return fetch_local_rss_feeds(city or "Atlanta")

def fetch_police():
    return fetch_police_feed()

def fetch_newsapi(city: str = None):
    return fetch_newsapi_events(city or "Atlanta")

def fetch_all_events():
    return fetch_all_real_events()

# ---- Wrap fetching functions as FunctionTools ----
fetch_rss_tool = FunctionTool(fetch_rss)
fetch_police_tool = FunctionTool(fetch_police)
fetch_newsapi_tool = FunctionTool(fetch_newsapi)
fetch_all_tool = FunctionTool(fetch_all_events)

# ---- Wrap classification + saving as a FunctionTool ----
def classify_and_save(text: str):
    threat_type = analyze_threat(text)
    saved_type = save_threat(text)
    return {"threat_type": threat_type, "saved_type": saved_type}

save_and_classify_tool = FunctionTool(classify_and_save)
