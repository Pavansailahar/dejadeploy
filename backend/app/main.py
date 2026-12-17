"""FastAPI entrypoint for DéjàDeploy."""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import org_profile
from app.api.routes_demo import router as demo_router
from app.api.routes_github import router as github_router
from app.api.routes_incidents import router as incidents_router
from app.api.routes_memory import router as memory_router
from app.api.routes_prs import router as prs_router
from app.config import settings
from app.db import init_db
from app.memory.client import acheck_hindsight_health
from app.security import BodySizeAndHeadersMiddleware, RateLimitMiddleware

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize SQLite tables on startup and surface unsafe configuration."""
    init_db()
    org_profile.get_profile()
    if not settings.has_admin_token:
        logger.warning(
            "DEJADEPLOY_ADMIN_TOKEN is not set: console/admin endpoints are unauthenticated "
            "(fine for local demos; set a strong token for any shared deployment)."
        )
    if not settings.has_webhook_token:
        logger.warning(
            "DEJADEPLOY_WEBHOOK_TOKEN is not configured: POST /analyze is disabled until it is set."
        )
    logger.info("DéjàDeploy backend ready for org=%s", settings.dejadeploy_org)
    yield


app = FastAPI(
    title="DéjàDeploy API",
    version="1.0.0",
    description="PR-time AI reviewer powered by Hindsight memory and Groq/OpenRouter",
    lifespan=lifespan,
)

# Order matters: middleware added later wraps earlier ones, so CORS is outermost
# and can decorate rate-limit / size-limit error responses too.
app.add_middleware(BodySizeAndHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(prs_router)
app.include_router(github_router)
app.include_router(incidents_router)
app.include_router(memory_router)
app.include_router(demo_router)


@app.get("/health")
async def health() -> dict[str, object]:
    """Return service health and configured integration status."""
    llm_provider = (
        "groq" if settings.has_groq_key else ("openrouter" if settings.has_openrouter_key else "none")
    )
    hindsight_ok = await acheck_hindsight_health()
    return {
        "status": "ok",
        "version": app.version,
        "org": settings.dejadeploy_org,
        "hindsight_configured": settings.has_hindsight_key,
        "hindsight_reachable": hindsight_ok,
        "hindsight_url": settings.hindsight_api_url,
        "llm_configured": settings.has_groq_key or settings.has_openrouter_key,
        "llm_provider": llm_provider,
        "groq_configured": settings.has_groq_key,
        "openrouter_configured": settings.has_openrouter_key,
        "auth": {
            "admin_token_configured": settings.has_admin_token,
            "webhook_token_configured": settings.has_webhook_token,
        },
        "demo_enabled": settings.dejadeploy_demo_enabled,
        "rate_limit_per_minute": settings.rate_limit_per_minute,
        "band_enabled": settings.band_enabled,
    }
