"""Authentication dependencies, rate limiting, and HTTP security middleware."""

from __future__ import annotations

import hmac
import json
import threading
import time
from collections import deque

from fastapi import Header, HTTPException, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings


def _tokens_match(provided: str | None, expected: str) -> bool:
    if not provided:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))


async def require_analyze_token(
    x_dejadeploy_token: str | None = Header(default=None, alias="X-DejaDeploy-Token"),
) -> None:
    """Dependency for ``POST /analyze``: requires the configured webhook token.

    Fails closed: if no real token is configured the endpoint is disabled (503)
    rather than silently accepting any caller-supplied value.
    """
    if not settings.has_webhook_token:
        raise HTTPException(
            status_code=503,
            detail="DEJADEPLOY_WEBHOOK_TOKEN is not configured; /analyze is disabled.",
        )
    if not _tokens_match(x_dejadeploy_token, settings.dejadeploy_webhook_token.strip()):
        raise HTTPException(status_code=401, detail="Invalid or missing X-DejaDeploy-Token")


async def require_admin_token(
    request: Request,
    x_dejadeploy_token: str | None = Header(default=None, alias="X-DejaDeploy-Token"),
) -> None:
    """Dependency for console/admin endpoints.

    When ``DEJADEPLOY_ADMIN_TOKEN`` is configured (recommended for any shared or
    public deployment) every request must carry a matching ``X-DejaDeploy-Token``.
    For read-only GET requests (browser ``EventSource`` cannot set headers) a
    ``token`` query parameter is accepted as a fallback. When the token is left
    empty the API runs in local demo mode and logs a warning at startup.
    """
    if not settings.has_admin_token:
        return
    provided = x_dejadeploy_token
    if not provided and request.method == "GET":
        provided = request.query_params.get("token")
    if not _tokens_match(provided, settings.dejadeploy_admin_token.strip()):
        raise HTTPException(status_code=401, detail="Invalid or missing X-DejaDeploy-Token")


async def require_demo_enabled() -> None:
    """Dependency that disables demo replay/reset endpoints when demo mode is off."""
    if not settings.dejadeploy_demo_enabled:
        raise HTTPException(status_code=403, detail="Demo endpoints are disabled on this deployment.")


class SlidingWindowRateLimiter:
    """In-process per-client sliding-window rate limiter.

    Suitable for a single instance / prototype deployment. For multi-replica
    production deployments put a shared limiter (API gateway, Redis) in front.
    """

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window_sec: float = 60.0) -> bool:
        now = time.monotonic()
        cutoff = now - window_sec
        with self._lock:
            bucket = self._hits.setdefault(key, deque())
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                return False
            bucket.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Reject requests that exceed ``settings.rate_limit_per_minute`` per client IP."""

    async def dispatch(self, request: Request, call_next):
        if request.url.path == "/health" or request.method == "OPTIONS":
            return await call_next(request)
        limit = settings.rate_limit_per_minute
        if limit > 0:
            client_host = request.client.host if request.client else "unknown"
            if not rate_limiter.allow(client_host, limit):
                return Response(
                    content=json.dumps({"detail": "Rate limit exceeded. Try again shortly."}),
                    status_code=429,
                    media_type="application/json",
                    headers={"Retry-After": "60"},
                )
        return await call_next(request)


class BodySizeAndHeadersMiddleware(BaseHTTPMiddleware):
    """Enforce a maximum request body size and attach baseline security headers."""

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > settings.max_request_bytes:
                    return Response(
                        content=json.dumps({"detail": "Request body too large."}),
                        status_code=413,
                        media_type="application/json",
                    )
            except ValueError:
                pass
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        return response
