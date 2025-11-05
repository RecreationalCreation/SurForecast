"""
Rate Limiting Middleware

Implements per-user rate limiting based on subscription plan:
- Free plan: 500 requests per month
- Pro plan: 5000 requests per month

Uses in-memory cache (can be replaced with Redis for production).
Rate limit is tracked per user_id from JWT token.

When limit is exceeded, returns 429 Too Many Requests.
"""

import logging
import time
from typing import Dict, Tuple
from datetime import datetime, timedelta
from fastapi import Request, HTTPException, status
from collections import defaultdict

logger = logging.getLogger(__name__)


class RateLimitStore:
    """
    In-memory rate limit store.
    
    Tracks requests per user per month.
    Can be replaced with Redis for production.
    
    Structure:
        {
            "user_id": {
                "month_key": "2025-11",
                "count": 42,
                "reset_at": 1730784000
            }
        }
    """
    
    def __init__(self):
        self.data: Dict[str, Dict] = {}
    
    def get_month_key(self) -> str:
        """Get current month key in format YYYY-MM"""
        now = datetime.utcnow()
        return now.strftime("%Y-%m")
    
    def get_reset_time(self) -> float:
        """Get Unix timestamp for start of next month"""
        now = datetime.utcnow()
        next_month = now.replace(day=1) + timedelta(days=32)
        next_month = next_month.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return next_month.timestamp()
    
    def increment(self, user_id: str) -> Tuple[int, int, int]:
        """
        Increment request count for user.
        
        Returns:
            (current_count, limit, seconds_until_reset)
        """
        month_key = self.get_month_key()
        reset_at = self.get_reset_time()
        
        if user_id not in self.data:
            self.data[user_id] = {
                "month_key": month_key,
                "count": 0,
                "reset_at": reset_at,
            }
        
        user_data = self.data[user_id]
        
        # If month changed, reset counter
        if user_data["month_key"] != month_key:
            user_data["month_key"] = month_key
            user_data["count"] = 0
            user_data["reset_at"] = reset_at
        
        user_data["count"] += 1
        
        return (
            user_data["count"],
            int(user_data["reset_at"] - time.time()),
        )
    
    def get_usage(self, user_id: str) -> Tuple[int, int]:
        """
        Get current usage for user.
        
        Returns:
            (current_count, seconds_until_reset)
        """
        if user_id not in self.data:
            return (0, int(self.get_reset_time() - time.time()))
        
        user_data = self.data[user_id]
        month_key = self.get_month_key()
        
        # Reset if month changed
        if user_data["month_key"] != month_key:
            user_data["month_key"] = month_key
            user_data["count"] = 0
            user_data["reset_at"] = self.get_reset_time()
        
        return (
            user_data["count"],
            int(user_data["reset_at"] - time.time()),
        )


# Global rate limit store
rate_limit_store = RateLimitStore()


def get_rate_limit_for_plan(plan: str) -> int:
    """
    Get monthly request limit for subscription plan.
    
    Args:
        plan: "free" or "pro" (defaults to "free")
    
    Returns:
        Monthly request limit
    """
    limits = {
        "free": 500,
        "pro": 5000,
    }
    return limits.get(plan, 500)  # Default to free plan


async def rate_limit_middleware(request: Request, plan: str = "free") -> None:
    """
    Check rate limit for user.
    
    Args:
        request: FastAPI Request
        plan: User subscription plan ("free" or "pro")
    
    Raises:
        HTTPException 429: Rate limit exceeded
    """
    # Skip rate limiting for health checks
    if request.url.path in ["/health", "/api/beach/health", "/api/forecast/health"]:
        return
    
    # Try to get user_id from Authorization header
    auth_header = request.headers.get("Authorization", "")
    
    if not auth_header.startswith("Bearer "):
        # Not authenticated - use IP address as fallback
        user_id = request.client.host if request.client else "unknown"
    else:
        # Extract user_id from token
        token = auth_header.replace("Bearer ", "").strip()
        try:
            import jwt
            import os
            
            supabase_key = os.getenv("SUPABASE_KEY")
            if supabase_key:
                payload = jwt.decode(
                    token,
                    supabase_key,
                    algorithms=["HS256"],
                    options={"verify_signature": False}  # Don't verify, just extract
                )
                user_id = payload.get("sub", "unknown")
            else:
                user_id = request.client.host if request.client else "unknown"
        except Exception:
            user_id = request.client.host if request.client else "unknown"
    
    # Check rate limit
    limit = get_rate_limit_for_plan(plan)
    current_count, seconds_until_reset = rate_limit_store.increment(user_id)
    
    if current_count > limit:
        logger.warning(
            f"Rate limit exceeded for user {user_id}: {current_count}/{limit} "
            f"(plan={plan}, reset in {seconds_until_reset}s)"
        )
        
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Plan: {plan} ({limit} requests/month). "
                   f"Try again in {seconds_until_reset} seconds.",
            headers={
                "X-RateLimit-Limit": str(limit),
                "X-RateLimit-Remaining": str(max(0, limit - current_count)),
                "X-RateLimit-Reset": str(int(time.time()) + seconds_until_reset),
            },
        )
    
    # Add rate limit headers to response
    request.state.rate_limit_limit = limit
    request.state.rate_limit_remaining = limit - current_count
    request.state.rate_limit_reset = int(time.time()) + seconds_until_reset


class RateLimitMiddleware:
    """
    Middleware to add rate limit headers to responses.
    
    Usage in main.py:
        app.add_middleware(RateLimitMiddleware)
    """
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        """ASGI middleware handler"""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        # Create a request object to access headers
        request = Request(scope)
        
        # For now, just pass through
        # Rate limiting headers will be added by response middleware if needed
        await self.app(scope, receive, send)


class RateLimitedDependency:
    """
    Dependency to protect endpoints with rate limiting.
    
    Usage:
        from app.services.rate_limiter import RateLimitedDependency
        
        rate_limiter = RateLimitedDependency(plan="free")
        
        @router.get("/protected")
        async def protected_route(
            user = Depends(get_current_user),
            _rate_limit = Depends(rate_limiter),
        ):
            return {"message": "ok"}
    """
    
    def __init__(self, plan: str = "free"):
        """
        Args:
            plan: Default subscription plan ("free" or "pro")
        """
        self.plan = plan
    
    async def __call__(self, request: Request) -> None:
        """
        Check rate limit for current request.
        
        Raises:
            HTTPException 429: Rate limit exceeded
        """
        await rate_limit_middleware(request, plan=self.plan)


def get_rate_limit_headers(request: Request) -> Dict[str, str]:
    """
    Get rate limit headers from request state.
    
    Returns:
        Dictionary with X-RateLimit-* headers
    """
    headers = {}
    
    if hasattr(request.state, "rate_limit_limit"):
        headers["X-RateLimit-Limit"] = str(request.state.rate_limit_limit)
        headers["X-RateLimit-Remaining"] = str(request.state.rate_limit_remaining)
        headers["X-RateLimit-Reset"] = str(request.state.rate_limit_reset)
    
    return headers

