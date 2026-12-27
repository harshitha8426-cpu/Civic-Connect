"""Security utilities for CivicConnect authentication and authorization."""

import hashlib
import secrets
from typing import Optional
from datetime import datetime, timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi.security import OAuth2PasswordBearer


# Password hashing context
pwd_context = CryptContext(
    schemes=["bcrypt"],  # bcrypt is robust and widely supported
    deprecated="auto",
)


def hash_password(password: str) -> str:
    """Hash a plaintext password."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def generate_secret_key() -> str:
    """Generate a secure random secret key."""
    return secrets.token_urlsafe(32)


def decode_jwt_token(token: str, secret_key: str, algorithms: list = None) -> Optional[dict]:
    """Decode and validate a JWT token."""
    if algorithms is None:
        algorithms = ["HS256"]
    
    try:
        payload = jwt.decode(token, secret_key, algorithms=algorithms)
        return payload
    except JWTError:
        return None


def create_access_token(
    subject: dict,
    expires_delta: Optional[timedelta] = None,
    secret_key: str = None,
) -> str:
    """Create a JWT access token."""
    if secret_key is None:
        secret_key = SECRET_KEY
    
    now = datetime.utcnow()
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=15)
    
    to_encode = subject.copy()
    to_encode.update({
        "exp": expire,
        "iat": now,
        "sub": subject.get("user_id", ""),
    })
    
    encoded_jwt = jwt.encode(to_encode, secret_key, algorithm="HS256")
    return encoded_jwt


def extract_token_payload(
    authorization: str,
    secret_key: str = None,
) -> Optional[dict]:
    """Extract payload from Authorization header."""
    if secret_key is None:
        secret_key = SECRET_KEY
    
    try:
        # Remove "Bearer " prefix if present
        if authorization.startswith("Bearer "):
            token = authorization[7:]
        else:
            token = authorization
        
        return decode_jwt_token(token, secret_key)
    except Exception:
        return None


# OAuth2 password bearer for FastAPI OAuth2 flows
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db_session = Depends(...),  # Would be injected
) -> dict:
    """Get current user from JWT token. Dependency for FastAPI routes."""
    payload = extract_token_payload(token)
    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials",
        )
    
    user_id: str = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="Token does not contain user identifier",
        )
    
    return {"user_id": user_id, "token_payload": payload}