"""
Caching service - in-memory and Redis caching for performance optimization.
"""
import json
import logging
import hashlib
from typing import Any, Optional, Dict
from functools import wraps
import time

logger = logging.getLogger(__name__)

# In-memory cache as fallback
_memory_cache: Dict[str, tuple[Any, float]] = {}
_cache_stats = {'hits': 0, 'misses': 0, 'sets': 0}

# Try to import Redis, but don't fail if not available
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available, using in-memory cache only")


class CacheService:
    """Caching service with Redis and in-memory fallback."""
    
    def __init__(self, redis_url: str = "redis://localhost:6379/0"):
        self.redis_client = None
        self.use_redis = False
        
        if REDIS_AVAILABLE:
            try:
                self.redis_client = redis.from_url(redis_url)
                self.redis_client.ping()
                self.use_redis = True
                logger.info("Redis cache initialized successfully")
            except Exception as e:
                logger.warning(f"Redis connection failed, using memory cache: {e}")
                self.use_redis = False
        else:
            logger.info("Using in-memory cache")
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        try:
            if self.use_redis:
                value = self.redis_client.get(key)
                if value:
                    _cache_stats['hits'] += 1
                    return json.loads(value)
                _cache_stats['misses'] += 1
                return None
            else:
                # Memory cache
                if key in _memory_cache:
                    value, expiry = _memory_cache[key]
                    if expiry == 0 or expiry > time.time():
                        _cache_stats['hits'] += 1
                        return value
                    else:
                        del _memory_cache[key]
                _cache_stats['misses'] += 1
                return None
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: int = 3600):
        """Set value in cache with TTL in seconds."""
        try:
            if self.use_redis:
                self.redis_client.setex(
                    key,
                    ttl,
                    json.dumps(value, default=str)
                )
            else:
                # Memory cache
                expiry = time.time() + ttl if ttl > 0 else 0
                _memory_cache[key] = (value, expiry)
                
                # Simple cleanup if memory cache gets too large
                if len(_memory_cache) > 1000:
                    self._cleanup_memory_cache()
            
            _cache_stats['sets'] += 1
        except Exception as e:
            logger.error(f"Cache set error: {e}")
    
    def delete(self, key: str):
        """Delete key from cache."""
        try:
            if self.use_redis:
                self.redis_client.delete(key)
            else:
                if key in _memory_cache:
                    del _memory_cache[key]
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
    
    def clear(self):
        """Clear all cache."""
        try:
            if self.use_redis:
                self.redis_client.flushdb()
            else:
                _memory_cache.clear()
            logger.info("Cache cleared")
        except Exception as e:
            logger.error(f"Cache clear error: {e}")
    
    def exists(self, key: str) -> bool:
        """Check if key exists in cache."""
        try:
            if self.use_redis:
                return self.redis_client.exists(key) > 0
            else:
                if key in _memory_cache:
                    _, expiry = _memory_cache[key]
                    if expiry == 0 or expiry > time.time():
                        return True
                    else:
                        del _memory_cache[key]
                return False
        except Exception as e:
            logger.error(f"Cache exists error: {e}")
            return False
    
    def get_stats(self) -> Dict:
        """Get cache statistics."""
        total_requests = _cache_stats['hits'] + _cache_stats['misses']
        hit_rate = (_cache_stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        stats = {
            'hits': _cache_stats['hits'],
            'misses': _cache_stats['misses'],
            'sets': _cache_stats['sets'],
            'hit_rate': hit_rate,
            'backend': 'redis' if self.use_redis else 'memory'
        }
        
        if not self.use_redis:
            stats['memory_keys'] = len(_memory_cache)
        
        return stats
    
    def _cleanup_memory_cache(self):
        """Remove expired entries from memory cache."""
        now = time.time()
        expired_keys = [
            key for key, (_, expiry) in _memory_cache.items()
            if expiry > 0 and expiry < now
        ]
        for key in expired_keys:
            del _memory_cache[key]
        logger.debug(f"Cleaned up {len(expired_keys)} expired cache entries")
    
    @staticmethod
    def generate_key(*args, **kwargs) -> str:
        """Generate cache key from arguments."""
        key_data = json.dumps({'args': args, 'kwargs': kwargs}, sort_keys=True, default=str)
        return hashlib.md5(key_data.encode()).hexdigest()


# Decorator for caching function results
def cached(ttl: int = 3600, key_prefix: str = ""):
    """
    Decorator to cache function results.
    
    Usage:
        @cached(ttl=300, key_prefix="github_pr")
        def get_pr_data(repo, pr_number):
            return expensive_operation()
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            cache_key = f"{key_prefix}:{func.__name__}:{CacheService.generate_key(*args, **kwargs)}"
            
            # Try to get from cache
            cache_service = CacheService()
            cached_result = cache_service.get(cache_key)
            
            if cached_result is not None:
                logger.debug(f"Cache hit for {func.__name__}")
                return cached_result
            
            # Execute function
            logger.debug(f"Cache miss for {func.__name__}")
            result = func(*args, **kwargs)
            
            # Store in cache
            cache_service.set(cache_key, result, ttl=ttl)
            
            return result
        
        return wrapper
    return decorator


# Global cache instance
_cache_instance = None

def get_cache() -> CacheService:
    """Get global cache instance."""
    global _cache_instance
    if _cache_instance is None:
        _cache_instance = CacheService()
    return _cache_instance

