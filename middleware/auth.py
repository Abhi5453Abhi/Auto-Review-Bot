"""
Authentication middleware.
"""
import logging
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from jose import JWTError, jwt
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# In production, load from secure config
SECRET_KEY = "your-secret-key-here-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30


class AuthMiddleware(BaseHTTPMiddleware):
    """Authentication middleware for API endpoints."""
    
    def __init__(self, app, require_auth: bool = False):
        super().__init__(app)
        self.require_auth = require_auth
        self.public_paths = [
            "/",
            "/health",
            "/webhook",
            "/docs",
            "/openapi.json",
            "/redoc"
        ]
    
    async def dispatch(self, request: Request, call_next):
        # Skip auth for public paths
        if any(request.url.path.startswith(path) for path in self.public_paths):
            return await call_next(request)
        
        # If auth not required, just pass through
        if not self.require_auth:
            return await call_next(request)
        
        # Check for API key or JWT token
        api_key = request.headers.get("X-API-Key")
        auth_header = request.headers.get("Authorization")
        
        if api_key:
            # Validate API key
            if not self._validate_api_key(api_key):
                raise HTTPException(status_code=401, detail="Invalid API key")
        elif auth_header and auth_header.startswith("Bearer "):
            # Validate JWT token
            token = auth_header.split(" ")[1]
            if not self._validate_token(token):
                raise HTTPException(status_code=401, detail="Invalid or expired token")
        else:
            raise HTTPException(
                status_code=401,
                detail="Authentication required. Provide X-API-Key or Bearer token."
            )
        
        return await call_next(request)
    
    def _validate_api_key(self, api_key: str) -> bool:
        """Validate API key."""
        # In production, check against database
        # For now, accept any non-empty key
        return len(api_key) > 0
    
    def _validate_token(self, token: str) -> bool:
        """Validate JWT token."""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            username = payload.get("sub")
            exp = payload.get("exp")
            
            if username is None or exp is None:
                return False
            
            # Check expiration
            if datetime.utcnow().timestamp() > exp:
                return False
            
            return True
        except JWTError:
            return False


def create_access_token(data: dict, expires_delta: timedelta = None):
    """Create JWT access token."""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    
    return encoded_jwt

