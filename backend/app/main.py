"""FastAPI entrypoint for DéjàDeploy."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_demo import router as demo_router
from app.api.routes_github import router as github_router
from app.api.routes_incidents import router as incidents_router
from app.api.routes_memory import router as memory_router
from app.api.routes_prs import router as prs_router
from app.config import settings
from app.db import init_db
from app.memory.client import acheck_hindsight_health


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize SQLite tables on startup."""
    init_db()
    yield


app = FastAPI(
    title="DéjàDeploy API",
    version="0.1.0",
    description="PR-time AI reviewer powered by Hindsight memory and Groq/OpenRouter",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000", "http://127.0.0.1:3000"],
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
        "org": settings.dejadeploy_org,
        "hindsight_configured": settings.has_hindsight_key,
        "hindsight_reachable": hindsight_ok,
        "hindsight_url": settings.hindsight_api_url,
        "llm_configured": settings.has_groq_key or settings.has_openrouter_key,
        "llm_provider": llm_provider,
        "groq_configured": settings.has_groq_key,
        "openrouter_configured": settings.has_openrouter_key,
        "band_enabled": settings.band_enabled,
    }
