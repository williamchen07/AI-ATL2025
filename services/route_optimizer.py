# services/route_optimizer.py

def compute_route(start_lat, start_lon, end_lat, end_lon, constraints=None):
    """
    Simple mock route: draws a straight line between start and end
    and estimates an ETA. No external API calls are made.
    """
    route = [
        {"lat": start_lat, "lon": start_lon},
        {"lat": (start_lat + end_lat) / 2, "lon": (start_lon + end_lon) / 2},
        {"lat": end_lat, "lon": end_lon}
    ]
    eta_minutes = 8  # mock value for testing
    return {
        "route": route,
        "eta_minutes": eta_minutes,
        "notes": "Mock route successfully computed (no external API)."
    }
