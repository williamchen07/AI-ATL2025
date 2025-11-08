# utils/location.py
import geocoder

def get_current_location():
    """
    Returns latitude and longitude of the current user/city based on IP.
    """
    try:
        g = geocoder.ip('me')
        if g.ok:
            return g.latlng  # [lat, lon]
    except Exception as e:
        print("Error getting location:", e)
    # Fallback to a default location (e.g., Forest Park)
    return [33.6407, -84.4191]  # Forest Park, GA
