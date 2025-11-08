from .local_adk import FunctionTool
from typing import List, Dict, Any
from services import (
    fetch_local_rss_feeds,
    generate_mock_crimes,
    classify_threat,
    save_threat,
)
from services.route_optimizer import compute_route
from services.safe_zones import find_nearby_safe_zones


# ---- Define the actual Python functions ----
def _fetch_local_events(city: str = "Atlanta") -> List[Dict[str, Any]]:
    return fetch_local_rss_feeds(city)


def _generate_mock_crimes(count: int = 20) -> List[Dict[str, Any]]:
    return generate_mock_crimes(count)


def _classify_threat(text: str) -> str:
    return classify_threat(text)


def _save_threat(text: str) -> str:
    return save_threat(text)


def _optimize_route(args: dict) -> dict:
    return compute_route(
        args["start_lat"],
        args["start_lon"],
        args["end_lat"],
        args["end_lon"],
        args.get("constraints")
    )

def _find_safe_zones(args: dict) -> list:
    return find_nearby_safe_zones(
        args["lat"],
        args["lon"],
        args.get("radius_km", 3)
    )


# ---- Wrap the functions as ADK FunctionTools ----
fetch_local_tool = FunctionTool(_fetch_local_events)
mock_crimes_tool = FunctionTool(_generate_mock_crimes)
classify_tool = FunctionTool(_classify_threat)
save_threat_tool = FunctionTool(_save_threat)
optimize_route_tool = FunctionTool(_optimize_route)
find_safe_zones_tool = FunctionTool(_find_safe_zones)

