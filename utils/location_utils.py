from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError

def get_coordinates_from_location(location_str: str) -> tuple:
    """
    Get latitude and longitude from a location string (e.g., "Delhi", "Mumbai")
    """
    try:
        geolocator = Nominatim(user_agent="fresh_picks_pantry")
        location = geolocator.geocode(location_str)
        if location:
            return location.latitude, location.longitude
        else:
            return None, None
    except (GeocoderTimedOut, GeocoderServiceError):
        return None, None

def validate_coordinates(lat: float, lon: float) -> bool:
    """
    Validate if coordinates are within valid ranges
    """
    return -90 <= lat <= 90 and -180 <= lon <= 180