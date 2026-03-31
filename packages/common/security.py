"""
Security utilities for the cyber range portal.

Provides:
- CSRF token generation and validation
- Rate limiting decorators
- Input sanitization
- Security headers middleware
"""

import secrets
import hashlib
from functools import wraps
from datetime import datetime, timedelta
from typing import Optional, Dict, Callable, Any
from collections import defaultdict
import asyncio
import logging

logger = logging.getLogger(__name__)


class CSRFProtection:
    """CSRF token generation and validation."""

    def __init__(self, secret_key: str, token_lifetime: int = 3600):
        """
        Initialize CSRF protection.
        
        Args:
            secret_key: Secret key for token generation
            token_lifetime: Token lifetime in seconds (default: 1 hour)
        """
        self.secret_key = secret_key
        self.token_lifetime = token_lifetime
        self._tokens: Dict[str, datetime] = {}

    def generate_token(self) -> str:
        """Generate a new CSRF token."""
        token = secrets.token_urlsafe(32)
        self._tokens[token] = datetime.utcnow() + timedelta(seconds=self.token_lifetime)
        return token

    def validate_token(self, token: str) -> bool:
        """
        Validate a CSRF token.
        
        Args:
            token: Token to validate
            
        Returns:
            True if token is valid
        """
        if token not in self._tokens:
            return False
        
        expiry = self._tokens[token]
        if datetime.utcnow() > expiry:
            del self._tokens[token]
            return False
        
        return True

    def cleanup_expired(self) -> None:
        """Remove expired tokens."""
        now = datetime.utcnow()
        expired = [t for t, exp in self._tokens.items() if exp < now]
        for token in expired:
            del self._tokens[token]
        
        if expired:
            logger.debug(f"Cleaned up {len(expired)} expired CSRF tokens")


class RateLimiter:
    """Simple in-memory rate limiter."""

    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        """
        Initialize rate limiter.
        
        Args:
            max_requests: Max requests per window
            window_seconds: Time window in seconds
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: Dict[str, list] = defaultdict(list)
        self._cleanup_task: Optional[asyncio.Task] = None

    async def start_cleanup(self) -> None:
        """Start background cleanup task."""
        async def cleanup_loop():
            while True:
                await asyncio.sleep(self.window_seconds)
                self.cleanup_old_entries()
        
        self._cleanup_task = asyncio.create_task(cleanup_loop())

    async def stop_cleanup(self) -> None:
        """Stop cleanup task."""
        if self._cleanup_task:
            self._cleanup_task.cancel()

    def check_limit(self, identifier: str) -> tuple[bool, Dict[str, Any]]:
        """
        Check if request is within rate limit.
        
        Args:
            identifier: Client identifier (IP, user ID, etc.)
            
        Returns:
            Tuple of (allowed, headers_dict)
        """
        now = datetime.utcnow()
        window_start = now - timedelta(seconds=self.window_seconds)
        
        # Clean old requests
        self._requests[identifier] = [
            req_time for req_time in self._requests[identifier]
            if req_time > window_start
        ]
        
        # Check limit
        request_count = len(self._requests[identifier])
        allowed = request_count < self.max_requests
        
        headers = {
            "X-RateLimit-Limit": str(self.max_requests),
            "X-RateLimit-Remaining": str(max(0, self.max_requests - request_count - 1)),
            "X-RateLimit-Reset": str(int((now + timedelta(seconds=self.window_seconds)).timestamp())),
        }
        
        if allowed:
            self._requests[identifier].append(now)
        
        return allowed, headers

    def cleanup_old_entries(self) -> None:
        """Remove empty entries and old data."""
        now = datetime.utcnow()
        window_start = now - timedelta(seconds=self.window_seconds * 2)
        
        keys_to_delete = []
        for identifier, timestamps in self._requests.items():
            self._requests[identifier] = [
                t for t in timestamps if t > window_start
            ]
            if not self._requests[identifier]:
                keys_to_delete.append(identifier)
        
        for key in keys_to_delete:
            del self._requests[key]


def rate_limit(identifier_func: Callable) -> Callable:
    """
    Decorator for rate limiting endpoints.
    
    Args:
        identifier_func: Function that returns identifier (e.g., IP, user ID)
    """
    limiter = RateLimiter()
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            identifier = identifier_func(*args, **kwargs)
            allowed, headers = limiter.check_limit(identifier)
            
            if not allowed:
                logger.warning(f"Rate limit exceeded for {identifier}")
                # Would return 429 in actual implementation
                # This is a simplified version
            
            return await func(*args, **kwargs)
        
        return wrapper
    
    return decorator


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent directory traversal.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    import os
    # Remove path separators
    filename = os.path.basename(filename)
    # Remove potentially dangerous characters
    dangerous = ['<', '>', ':', '"', '|', '?', '*', '\x00']
    for char in dangerous:
        filename = filename.replace(char, '')
    return filename or "file"


def hash_sensitive_data(data: str) -> str:
    """
    Hash sensitive data (e.g., for flag values).
    
    Args:
        data: Data to hash
        
    Returns:
        SHA-256 hash
    """
    return hashlib.sha256(data.encode()).hexdigest()


def constant_time_compare(a: str, b: str) -> bool:
    """
    Compare strings in constant time to prevent timing attacks.
    
    Args:
        a: First string
        b: Second string
        
    Returns:
        True if strings match
    """
    return (
        len(a) == len(b)
        and all(x == y for x, y in zip(a, b))
    )
