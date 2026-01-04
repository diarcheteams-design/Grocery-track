from typing import List, Dict, Optional
from geopy.distance import geodesic

class DarkStoreMapper:
    """Map user location to nearest dark stores for each platform"""
    
    def __init__(self):
        # This data should ideally come from a database
        # For MVP, hardcode major stores
        self.stores = {
            'blinkit': [
                {'id': 'BLK_DL_001', 'lat': 28.7041, 'lon': 77.1025, 'area': 'Connaught Place', 'city': 'Delhi'},
                {'id': 'BLK_DL_002', 'lat': 28.5355, 'lon': 77.3910, 'area': 'Noida', 'city': 'Noida'},
                {'id': 'BLK_MU_001', 'lat': 19.0760, 'lon': 72.8777, 'area': 'Mumbai Central', 'city': 'Mumbai'},
                {'id': 'BLK_BL_001', 'lat': 12.9716, 'lon': 77.5946, 'area': 'MG Road', 'city': 'Bangalore'},
                {'id': 'BLK_HY_001', 'lat': 17.3850, 'lon': 78.4867, 'area': 'Hitech City', 'city': 'Hyderabad'},
            ],
            'zepto': [
                {'id': 'ZPT_DL_001', 'lat': 28.7041, 'lon': 77.1025, 'area': 'Central Delhi', 'city': 'Delhi'},
                {'id': 'ZPT_MU_001', 'lat': 19.0760, 'lon': 72.8777, 'area': 'South Mumbai', 'city': 'Mumbai'},
                {'id': 'ZPT_BL_001', 'lat': 12.9716, 'lon': 77.5946, 'area': 'Central Bangalore', 'city': 'Bangalore'},
            ],
            'bigbasket': [
                {'id': 'BB_DL_001', 'lat': 28.7041, 'lon': 77.1025, 'area': 'Delhi', 'city': 'Delhi'},
                {'id': 'BB_MU_001', 'lat': 19.0760, 'lon': 72.8777, 'area': 'Mumbai', 'city': 'Mumbai'},
                {'id': 'BB_BL_001', 'lat': 12.9716, 'lon': 77.5946, 'area': 'Bangalore', 'city': 'Bangalore'},
            ],
            'instamart': [
                {'id': 'IM_DL_001', 'lat': 28.7041, 'lon': 77.1025, 'area': 'Delhi NCR', 'city': 'Delhi'},
                {'id': 'IM_MU_001', 'lat': 19.0760, 'lon': 72.8777, 'area': 'Mumbai', 'city': 'Mumbai'},
                {'id': 'IM_BL_001', 'lat': 12.9716, 'lon': 77.5946, 'area': 'Bangalore', 'city': 'Bangalore'},
            ]
        }
    
    def get_nearest_store(self, platform: str, user_lat: float, user_lon: float) -> Optional[Dict]:
        """Find nearest dark store for given platform"""
        
        if platform not in self.stores:
            return None
        
        stores = self.stores[platform]
        
        nearest = None
        min_distance = float('inf')
        
        for store in stores:
            dist = geodesic(
                (user_lat, user_lon),
                (store['lat'], store['lon'])
            ).km
            
            if dist < min_distance:
                min_distance = dist
                nearest = store
        
        # Only return if within 10km radius
        if nearest and min_distance < 10:
            return {**nearest, 'distance_km': round(min_distance, 2)}
        
        return None
    
    def get_all_nearby_stores(self, user_lat: float, user_lon: float, radius_km: float = 10) -> Dict:
        """Get all dark stores within radius for all platforms"""
        
        result = {}
        
        for platform, stores in self.stores.items():
            nearby = []
            for store in stores:
                dist = geodesic((user_lat, user_lon), (store['lat'], store['lon'])).km
                if dist <= radius_km:
                    nearby.append({**store, 'distance_km': round(dist, 2)})
            
            result[platform] = sorted(nearby, key=lambda x: x['distance_km'])
        
        return result

# Global instance
store_mapper = DarkStoreMapper()