import random
import aiohttp
from typing import Optional, List, Dict
from datetime import datetime, timedelta
import asyncio

class ProxyPool:
    """Manage proxy rotation with health checks and location-based selection"""
    
    def __init__(self, proxies: List[Dict]):
        """
        proxies = [
            {
                'url': 'http://user:pass@proxy1.com:8000',
                'region': 'delhi',
                'lat': 28.7,
                'lon': 77.1,
                'country': 'IN'
            },
            ...
        ]
        """
        self.proxies = proxies
        self.failed_proxies = {}  # Track failures with cooldown
        self.last_used = {}  # Track usage for rate limiting
        self.usage_count = {}  # Track usage frequency
    
    def get_nearest_proxy(self, user_lat: float, user_lon: float) -> Optional[Dict]:
        """Get proxy closest to user location"""
        
        available = [p for p in self.proxies if not self._is_failed(p['url'])]
        
        if not available:
            # If all nearby proxies failed, reset cooldown
            self._reset_failed()
            available = self.proxies
        
        # Calculate distance to each proxy
        def distance(proxy):
            return ((proxy['lat'] - user_lat)**2 + (proxy['lon'] - user_lon)**2)**0.5
        
        # Sort by distance
        nearest_proxies = sorted(available, key=distance)
        
        # Return closest that hasn't been used recently
        for proxy in nearest_proxies:
            if not self._recently_used(proxy['url']):
                self.last_used[proxy['url']] = datetime.now()
                if proxy['url'] not in self.usage_count:
                    self.usage_count[proxy['url']] = 0
                self.usage_count[proxy['url']] += 1
                return proxy
        
        # If all nearby proxies recently used, return closest anyway
        return nearest_proxies[0] if nearest_proxies else random.choice(self.proxies)
    
    def get_random_proxy(self) -> Optional[Dict]:
        """Get random proxy for load balancing"""
        available = [p for p in self.proxies if not self._is_failed(p['url'])]
        if not available:
            self._reset_failed()
            available = self.proxies
        return random.choice(available) if available else random.choice(self.proxies)
    
    def mark_failed(self, proxy_url: str, cooldown_minutes: int = 5):
        """Mark proxy as failed (cooldown period)"""
        self.failed_proxies[proxy_url] = datetime.now() + timedelta(minutes=cooldown_minutes)
    
    def mark_success(self, proxy_url: str):
        """Mark proxy as successful"""
        if proxy_url in self.failed_proxies:
            del self.failed_proxies[proxy_url]
    
    def _is_failed(self, proxy_url: str) -> bool:
        """Check if proxy is in failed state"""
        if proxy_url in self.failed_proxies:
            if datetime.now() < self.failed_proxies[proxy_url]:
                return True
            else:
                # Cooldown expired, remove from failed list
                del self.failed_proxies[proxy_url]
        return False
    
    def _recently_used(self, proxy_url: str, seconds: int = 3) -> bool:
        """Check if proxy was used recently (rate limiting)"""
        if proxy_url in self.last_used:
            return (datetime.now() - self.last_used[proxy_url]).seconds < seconds
        return False
    
    def _reset_failed(self):
        """Emergency reset of all failed proxies"""
        self.failed_proxies.clear()
    
    def get_stats(self) -> Dict:
        """Get proxy pool statistics"""
        return {
            'total_proxies': len(self.proxies),
            'failed_proxies': len(self.failed_proxies),
            'usage_counts': self.usage_count.copy()
        }

# Example proxy configuration (replace with your actual proxy service)
PROXY_LIST = [
    {
        'url': 'http://user:pass@proxy-delhi.example.com:8000',
        'region': 'delhi',
        'lat': 28.7041,
        'lon': 77.1025,
        'country': 'IN'
    },
    {
        'url': 'http://user:pass@proxy-mumbai.example.com:8000',
        'region': 'mumbai',
        'lat': 19.0760,
        'lon': 72.8777,
        'country': 'IN'
    },
    {
        'url': 'http://user:pass@proxy-bangalore.example.com:8000',
        'region': 'bangalore',
        'lat': 12.9716,
        'lon': 77.5946,
        'country': 'IN'
    },
    # Add more proxies as needed
]

# Initialize proxy pool with example proxies
# In production, load these from environment variables or a secure config
proxy_pool = ProxyPool(PROXY_LIST)