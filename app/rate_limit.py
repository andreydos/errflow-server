"""Simple in-memory rate limiting per project."""

import time
from collections import defaultdict
from dataclasses import dataclass, field
from threading import Lock

from fastapi import HTTPException, Request, status

from app.settings import get_settings


@dataclass
class RateLimitBucket:
    """Token bucket for rate limiting."""

    tokens: int
    last_refill: float = field(default_factory=time.time)


class RateLimiter:
    """
    Simple in-memory rate limiter using sliding window counter.
    
    Note: This implementation is suitable for single-instance deployments.
    For production multi-instance deployments, use Redis-based rate limiting.
    """

    def __init__(self) -> None:
        self._buckets: dict[str, RateLimitBucket] = defaultdict(self._create_bucket)
        self._lock = Lock()

    def _create_bucket(self) -> RateLimitBucket:
        """Create a new rate limit bucket with full tokens."""
        settings = get_settings()
        return RateLimitBucket(tokens=settings.rate_limit_requests)

    def _refill_bucket(self, bucket: RateLimitBucket) -> None:
        """Refill bucket based on elapsed time."""
        settings = get_settings()
        now = time.time()
        elapsed = now - bucket.last_refill

        if elapsed >= settings.rate_limit_window_seconds:
            # Full refill after window expires
            bucket.tokens = settings.rate_limit_requests
            bucket.last_refill = now
        elif elapsed > 0:
            # Partial refill based on elapsed time (sliding window)
            refill_rate = settings.rate_limit_requests / settings.rate_limit_window_seconds
            tokens_to_add = int(elapsed * refill_rate)
            if tokens_to_add > 0:
                bucket.tokens = min(
                    bucket.tokens + tokens_to_add,
                    settings.rate_limit_requests,
                )
                bucket.last_refill = now

    def check_rate_limit(self, project_key: str) -> tuple[bool, int]:
        """
        Check if request is within rate limit.
        
        Returns:
            Tuple of (is_allowed, remaining_tokens)
        """
        with self._lock:
            bucket = self._buckets[project_key]
            self._refill_bucket(bucket)

            if bucket.tokens > 0:
                bucket.tokens -= 1
                return True, bucket.tokens
            return False, 0

    def get_remaining(self, project_key: str) -> int:
        """Get remaining requests for a project."""
        with self._lock:
            if project_key in self._buckets:
                bucket = self._buckets[project_key]
                self._refill_bucket(bucket)
                return bucket.tokens
            return get_settings().rate_limit_requests


# Global rate limiter instance
_rate_limiter: RateLimiter | None = None


def get_rate_limiter() -> RateLimiter:
    """Get or create the global rate limiter."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter


async def check_rate_limit(request: Request, project_key: str) -> None:
    """
    Check rate limit for a project.
    
    Raises HTTPException 429 if rate limit exceeded.
    Adds rate limit headers to the response.
    """
    settings = get_settings()
    limiter = get_rate_limiter()
    allowed, remaining = limiter.check_rate_limit(project_key)

    # Store rate limit info for response headers
    request.state.rate_limit_limit = settings.rate_limit_requests
    request.state.rate_limit_remaining = remaining
    request.state.rate_limit_window = settings.rate_limit_window_seconds

    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Max {settings.rate_limit_requests} requests per {settings.rate_limit_window_seconds} seconds.",
            headers={
                "X-RateLimit-Limit": str(settings.rate_limit_requests),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(settings.rate_limit_window_seconds),
                "Retry-After": str(settings.rate_limit_window_seconds),
            },
        )


