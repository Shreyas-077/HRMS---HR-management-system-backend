"""
Rate limiting middleware using sliding window algorithm
"""

import time
from typing import Dict, Tuple
from collections import defaultdict, deque
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from loguru import logger

from app.config.settings import settings


class RateLimiter:
    """
    In-memory rate limiter using sliding window algorithm.
    Tracks requests per IP address and user.
    """
    
    def __init__(
        self,
        max_requests: int = None,
        window_seconds: int = 60
    ):
        """
        Initialize rate limiter.
        
        Args:
            max_requests: Maximum requests allowed per window (default from settings)
            window_seconds: Time window in seconds (default: 60)
        """
        self.max_requests = max_requests or settings.RATE_LIMIT_PER_MINUTE
        self.window_seconds = window_seconds
        
        # Storage: {identifier: deque([timestamp1, timestamp2, ...])}
        self.requests: Dict[str, deque] = defaultdict(lambda: deque())
    
    def _cleanup_old_requests(self, identifier: str, current_time: float) -> None:
        """
        Remove requests outside the current time window.
        
        Args:
            identifier: IP address or user identifier
            current_time: Current timestamp
        """
        cutoff_time = current_time - self.window_seconds
        
        # Remove timestamps older than the window
        while self.requests[identifier] and self.requests[identifier][0] < cutoff_time:
            self.requests[identifier].popleft()
    
    def is_allowed(self, identifier: str) -> Tuple[bool, Dict]:
        """
        Check if request is allowed under rate limit.
        
        Args:
            identifier: IP address or user identifier
            
        Returns:
            Tuple[bool, dict]: (is_allowed, rate_limit_info)
        """
        current_time = time.time()
        
        # Cleanup old requests
        self._cleanup_old_requests(identifier, current_time)
        
        # Count requests in current window
        request_count = len(self.requests[identifier])
        
        # Check if limit exceeded
        is_allowed = request_count < self.max_requests
        
        # Calculate rate limit info
        rate_limit_info = {
            "limit": self.max_requests,
            "remaining": max(0, self.max_requests - request_count),
            "reset": int(current_time + self.window_seconds),
            "window_seconds": self.window_seconds
        }
        
        if is_allowed:
            # Add current request timestamp
            self.requests[identifier].append(current_time)
        
        return is_allowed, rate_limit_info
    
    def get_identifier(self, request: Request) -> str:
        """
        Get unique identifier for rate limiting.
        Uses user_id if authenticated, otherwise IP address.
        
        Args:
            request: FastAPI request object
            
        Returns:
            str: Unique identifier
        """
        # Try to get user_id from request state (set by auth middleware)
        user = getattr(request.state, "user", None)
        if user and hasattr(user, "id"):
            return f"user:{user.id}"
        
        # Fallback to IP address
        # Check for forwarded IP (if behind proxy)
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            ip = forwarded.split(",")[0].strip()
        else:
            ip = request.client.host if request.client else "unknown"
        
        return f"ip:{ip}"


# Global rate limiter instance
rate_limiter = RateLimiter()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware for rate limiting requests.
    """
    
    async def dispatch(self, request: Request, call_next):
        """
        Process request and apply rate limiting.
        
        Args:
            request: FastAPI request object
            call_next: Next middleware or endpoint
            
        Returns:
            Response: HTTP response
            
        Raises:
            HTTPException: If rate limit exceeded (429)
        """
        # Skip rate limiting for health check and docs
        if request.url.path in ["/health", "/api/docs", "/api/redoc", "/api/openapi.json"]:
            return await call_next(request)
        
        # Get identifier for rate limiting
        identifier = rate_limiter.get_identifier(request)
        
        # Check rate limit
        is_allowed, rate_limit_info = rate_limiter.is_allowed(identifier)
        
        if not is_allowed:
            # Log rate limit violation
            logger.warning(
                f"Rate limit exceeded for {identifier} on {request.url.path}"
            )
            
            # Return 429 Too Many Requests
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "error": "Rate limit exceeded",
                    "message": f"Too many requests. Please try again in {rate_limit_info['window_seconds']} seconds.",
                    "rate_limit": rate_limit_info
                }
            )
        
        # Add rate limit headers to response
        response = await call_next(request)
        
        response.headers["X-RateLimit-Limit"] = str(rate_limit_info["limit"])
        response.headers["X-RateLimit-Remaining"] = str(rate_limit_info["remaining"])
        response.headers["X-RateLimit-Reset"] = str(rate_limit_info["reset"])
        
        return response


def create_rate_limiter(max_requests: int, window_seconds: int = 60) -> RateLimiter:
    """
    Create a custom rate limiter instance.
    Useful for specific endpoints with different limits.
    
    Args:
        max_requests: Maximum requests allowed per window
        window_seconds: Time window in seconds
        
    Returns:
        RateLimiter: Rate limiter instance
    """
    return RateLimiter(max_requests=max_requests, window_seconds=window_seconds)


# Custom rate limiters for specific use cases
strict_rate_limiter = create_rate_limiter(max_requests=10, window_seconds=60)  # 10/min for auth endpoints
relaxed_rate_limiter = create_rate_limiter(max_requests=120, window_seconds=60)  # 120/min for read endpoints
