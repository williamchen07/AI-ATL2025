# services/__init__.py
from .data_source_service import (
    fetch_local_rss_feeds,
    fetch_police_feed,
    fetch_newsapi_events,
    fetch_all_real_events,
    detect_city_from_ip
)
from .mock_crimes_service import generate_mock_crimes, save_mock_crimes_to_firestore
from .firebase_service import save_threat, classify_threat, reset_threats_collection
# route_optimizer may not exist yet; we'll add a simple one next
from .route_optimizer import compute_route
