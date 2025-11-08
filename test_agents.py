# test_agents.py

from adk_agents.agents import (
    threat_monitor_agent,
    safe_zone_agent,
    route_planner_agent
)

# ---- Test Threat Monitor Agent ----
threats = ["shooting", "gun", "robbery"]
for t in threats:
    print(f"Running _classify_threat with _classify_threat")
    result = threat_monitor_agent.run("_classify_threat", t)  # still just pass the string
    print(f"Threat: {t} → Classified as: {result}")

print("\n")

# ---- Test Safe Zone Agent ----
# Pass a single dict for lat/lon
coords = {"lat": 33.75, "lon": -84.39}
print(f"Running _find_safe_zones with _find_safe_zones")
safe_result = safe_zone_agent.run("_find_safe_zones", coords)
print(f"Safe zones near ({coords['lat']}, {coords['lon']}): {safe_result}")

print("\n")

# ---- Test Route Planner Agent ----
route_args = {
    "start_lat": 33.75,
    "start_lon": -84.39,
    "end_lat": 33.76,
    "end_lon": -84.38
}
print(f"Running _optimize_route with _optimize_route")
route_result = route_planner_agent.run("_optimize_route", route_args)
print(f"Optimized route from ({route_args['start_lat']}, {route_args['start_lon']}) to ({route_args['end_lat']}, {route_args['end_lon']}): {route_result}")
