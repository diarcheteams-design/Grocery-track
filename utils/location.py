import hashlib
from typing import Tuple
from geopy.distance import geodesic
import math

def get_location_hash(latitude: float, longitude: float, precision: int = 2) -> str:
    """
    Create location hash for caching
    precision=2 means ~1.1km radius (0.01 degree ≈ 1.1km)
    """
    lat_rounded = round(latitude, precision)
    lon_rounded = round(longitude, precision)
    return f"{lat_rounded:.{precision}f}_{lon_rounded:.{precision}f}"

def get_city_from_coords(latitude: float, longitude: float) -> str:
    """Map coordinates to city/area name"""

    # Major city centers (expand this list)
    cities = {
        'Delhi': (28.7041, 77.1025),
        'Mumbai': (19.0760, 72.8777),
        'Bangalore': (12.9716, 77.5946),
        'Hyderabad': (17.3850, 78.4867),
        'Chennai': (13.0827, 80.2707),
        'Kolkata': (22.5726, 88.3639),
        'Pune': (18.5204, 73.8567),
        'Ahmedabad': (23.0225, 72.5714)
    }

    min_distance = float('inf')
    nearest_city = 'Unknown'

    for city, (city_lat, city_lon) in cities.items():
        dist = geodesic((latitude, longitude), (city_lat, city_lon)).km
        if dist < min_distance:
            min_distance = dist
            nearest_city = city

    return nearest_city if min_distance < 50 else 'Unknown'

def get_pincode_estimate(latitude: float, longitude: float) -> str:
    """
    Estimate pincode from coordinates
    Use reverse geocoding API for production
    """
    # This is simplified - use Google Maps API or similar in production
    # For now, return area-based estimate
    
    city = get_city_from_coords(latitude, longitude)
    
    # Rough pincode mapping (expand this)
    pincode_map = {
        'Delhi': '110001',
        'Mumbai': '400001',
        'Bangalore': '560001',
        # Add more
    }
    
    return pincode_map.get(city, '000000')

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance in kilometers between two coordinates"""
    return geodesic((lat1, lon1), (lat2, lon2)).km

def round_coordinates(lat: float, lon: float, precision: int = 2) -> Tuple[float, float]:
    """Round coordinates to specified precision"""
    return round(lat, precision), round(lon, precision)