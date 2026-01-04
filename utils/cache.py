import redis
import json
from typing import Any, Optional
from datetime import datetime
import os

class CacheManager:
    """Cache manager with Redis support (fallback to in-memory)"""
    
    def __init__(self):
        # Try to connect to Redis, fallback to in-memory cache
        try:
            redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379')
            self.redis_client = redis.from_url(redis_url, decode_responses=True)
            self.redis_available = True
            print("Connected to Redis cache")
        except Exception as e:
            print(f"Redis connection failed: {e}. Using in-memory cache.")
            self.redis_client = None
            self.redis_available = False
        
        # In-memory cache as fallback
        self.memory_cache = {}

    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if self.redis_available:
            try:
                value = self.redis_client.get(key)
                if value is not None:
                    return json.loads(value)
            except Exception:
                # Fall back to memory cache
                pass

        # Check memory cache
        if key in self.memory_cache:
            cached_item = self.memory_cache[key]
            # Check if TTL expired
            if datetime.now().timestamp() < cached_item['expires_at']:
                return cached_item['value']
            else:
                # Remove expired item
                del self.memory_cache[key]

        return None

    def set(self, key: str, value: Any, ttl: int = 900) -> bool:
        """Set value in cache with TTL (default 15 minutes)"""
        if self.redis_available:
            try:
                self.redis_client.setex(key, ttl, json.dumps(value))
                return True
            except Exception:
                # Fall back to memory cache
                pass

        # Store in memory cache
        self.memory_cache[key] = {
            'value': value,
            'expires_at': datetime.now().timestamp() + ttl
        }
        return True
    
    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        success = False
        
        if self.redis_available:
            try:
                self.redis_client.delete(key)
                success = True
            except Exception:
                pass
        
        if key in self.memory_cache:
            del self.memory_cache[key]
            success = True
        
        return success
    
    def clear(self) -> bool:
        """Clear all cache"""
        success = False
        
        if self.redis_available:
            try:
                self.redis_client.flushdb()
                success = True
            except Exception:
                pass
        
        self.memory_cache.clear()
        return success
    
    def keys(self, pattern: str = "*") -> list:
        """Get all cache keys (Redis only)"""
        if self.redis_available:
            try:
                return self.redis_client.keys(pattern)
            except Exception:
                pass
        
        # For memory cache, return all keys
        return list(self.memory_cache.keys())

# Global cache instance
cache_manager = CacheManager()