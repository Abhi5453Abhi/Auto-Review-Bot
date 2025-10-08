"""
Rate limiting middleware to prevent abuse.
"""
import time
import logging
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from collections import defaultdict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class RateLimiter:
    """Simple in-memory rate limiter."""
    
    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = defaultdict(list)
    
    def is_allowed(self, identifier: str) -> tuple[bool, dict]:
        """Check if request is allowed and return rate limit info."""
        now = time.time()
        window_start = now - self.window_seconds
        
        # Clean old requests
        self.requests[identifier] = [
            req_time for req_time in self.requests[identifier]
            if req_time > window_start
        ]
        
        # Check limit
        current_requests = len(self.requests[identifier])
        
        if current_requests >= self.max_requests:
            oldest_request = min(self.requests[identifier])
            reset_time = oldest_request + self.window_seconds
            return False, {
                'limit': self.max_requests,
                'remaining': 0,
                'reset': int(reset_time)
            }
        
        # Add new request
        self.requests[identifier].append(now)
        
        return True, {
            'limit': self.max_requests,
            'remaining': self.max_requests - current_requests - 1,
            'reset': int(now + self.window_seconds)
        }
    
    def cleanup(self):
        """Clean up old entries (call periodically)."""
        now = time.time()
        window_start = now - self.window_seconds
        
        for identifier in list(self.requests.keys()):
            self.requests[identifier] = [
                req_time for req_time in self.requests[identifier]
                if req_time > window_start
            ]
            
            if not self.requests[identifier]:
                del self.requests[identifier]


class RateLimiterMiddleware(BaseHTTPMiddleware):
    """Rate limiting middleware for FastAPI."""
    
    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.limiter = RateLimiter(max_requests, window_seconds)
        self.last_cleanup = time.time()
    
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks
        if request.url.path in ["/", "/health", "/api/health"]:
            return await call_next(request)
        
        # Get identifier (IP or API key)
        identifier = self._get_identifier(request)
        
        # Check rate limit
        allowed, rate_info = self.limiter.is_allowed(identifier)
        
        if not allowed:
            logger.warning(f"Rate limit exceeded for {identifier}")
            raise HTTPException(
                status_code=429,
                detail={
                    "error": "Rate limit exceeded",
                    "limit": rate_info['limit'],
                    "reset": rate_info['reset']
                }
            )
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        response.headers["X-RateLimit-Limit"] = str(rate_info['limit'])
        response.headers["X-RateLimit-Remaining"] = str(rate_info['remaining'])
        response.headers["X-RateLimit-Reset"] = str(rate_info['reset'])
        
        # Periodic cleanup
        if time.time() - self.last_cleanup > 300:  # Every 5 minutes
            self.limiter.cleanup()
            self.last_cleanup = time.time()
        
        return response
    
    def _get_identifier(self, request: Request) -> str:
        """Get unique identifier for rate limiting."""
        # Try API key first
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"key:{api_key}"
        
        # Fall back to IP
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}"

