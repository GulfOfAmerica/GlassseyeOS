"""Authentication and authorization for Glasseye API"""

import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import HTTPException, Security, Depends
from fastapi.security import APIKeyHeader, HTTPBearer, HTTPAuthorizationCredentials
import jwt
from pydantic import BaseModel

from api.models import UserRole, APIKey


# Configuration
SECRET_KEY = secrets.token_urlsafe(32)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


# Security schemes
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
bearer_scheme = HTTPBearer(auto_error=False)


# In-memory storage (replace with database in production)
API_KEYS: Dict[str, APIKey] = {}
USERS: Dict[str, Dict[str, Any]] = {
    "admin": {
        "username": "admin",
        "password_hash": hashlib.sha256("glasseye2024".encode()).hexdigest(),
        "role": UserRole.ADMIN,
    }
}


def create_api_key(name: str, role: UserRole, expires_in_days: Optional[int] = None) -> APIKey:
    """Create a new API key"""
    key = f"gls_{secrets.token_urlsafe(32)}"
    
    expires_at = None
    if expires_in_days:
        expires_at = datetime.utcnow() + timedelta(days=expires_in_days)
    
    api_key = APIKey(
        key=key,
        name=name,
        role=role,
        created_at=datetime.utcnow(),
        expires_at=expires_at,
        is_active=True,
    )
    
    API_KEYS[key] = api_key
    return api_key


def verify_api_key(api_key: Optional[str] = Security(api_key_header)) -> APIKey:
    """Verify API key and return the key object"""
    if not api_key:
        raise HTTPException(status_code=401, detail="API key required")
    
    key_obj = API_KEYS.get(api_key)
    
    if not key_obj:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    if not key_obj.is_active:
        raise HTTPException(status_code=401, detail="API key is inactive")
    
    if key_obj.expires_at and key_obj.expires_at < datetime.utcnow():
        raise HTTPException(status_code=401, detail="API key has expired")
    
    # Update last used
    key_obj.last_used = datetime.utcnow()
    
    return key_obj


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    
    return encoded_jwt


def verify_token(credentials: Optional[HTTPAuthorizationCredentials] = Security(bearer_scheme)) -> Dict[str, Any]:
    """Verify JWT token"""
    if not credentials:
        raise HTTPException(status_code=401, detail="Bearer token required")
    
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


def authenticate_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    """Authenticate user with username and password"""
    user = USERS.get(username)
    
    if not user:
        return None
    
    password_hash = hashlib.sha256(password.encode()).hexdigest()
    
    if password_hash != user["password_hash"]:
        return None
    
    return user


def check_role(required_role: UserRole):
    """Dependency to check user role"""
    def role_checker(api_key: APIKey = Depends(verify_api_key)):
        role_hierarchy = {
            UserRole.ADMIN: 3,
            UserRole.OPERATOR: 2,
            UserRole.READONLY: 1,
        }
        
        user_level = role_hierarchy.get(api_key.role, 0)
        required_level = role_hierarchy.get(required_role, 0)
        
        if user_level < required_level:
            raise HTTPException(
                status_code=403,
                detail=f"Insufficient permissions. Required: {required_role.value}"
            )
        
        return api_key
    
    return role_checker


# Rate limiting (simple in-memory implementation)
RATE_LIMITS: Dict[str, list] = {}


def check_rate_limit(api_key: str, limit: int = 100, window: int = 60) -> bool:
    """Check if request is within rate limit"""
    now = datetime.utcnow()
    
    if api_key not in RATE_LIMITS:
        RATE_LIMITS[api_key] = []
    
    # Clean old requests
    cutoff = now - timedelta(seconds=window)
    RATE_LIMITS[api_key] = [ts for ts in RATE_LIMITS[api_key] if ts > cutoff]
    
    # Check limit
    if len(RATE_LIMITS[api_key]) >= limit:
        return False
    
    # Add current request
    RATE_LIMITS[api_key].append(now)
    return True


def rate_limit(limit: int = 100, window: int = 60):
    """Rate limiting dependency"""
    def limiter(api_key: APIKey = Depends(verify_api_key)):
        if not check_rate_limit(api_key.key, limit, window):
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded. Limit: {limit} requests per {window} seconds"
            )
        return api_key
    
    return limiter


# Initialize default API key
DEFAULT_API_KEY = create_api_key("default", UserRole.ADMIN)
print(f"Default API Key: {DEFAULT_API_KEY.key}")
