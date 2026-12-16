"""GitHub Action arbitrary-diff analysis endpoint."""

from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlmodel import Session

from app.agents.risk_reviewer import analyze_pr
from app.config import settings
from app.db import get_session
from app.models.analysis import RiskReport
from app.models.pull_request import AnalyzeDiffRequest, PullRequest
from app.services.diff_parser import parse_unified_diff

router = APIRouter(tags=["github-action"])


@router.post("/analyze", response_model=RiskReport)
async def analyze_arbitrary_diff(
    body: AnalyzeDiffRequest,
    x_dejadeploy_token: str | None = Header(default=None, alias="X-DejaDeploy-Token"),
    session: Session = Depends(get_session),
) -> RiskReport:
    """Analyze an arbitrary unified diff (invoked by GitHub Actions)."""
    expected = settings.dejadeploy_webhook_token
    if expected and expected != "replace_me" and x_dejadeploy_token != expected:
        raise HTTPException(status_code=401, detail="Invalid X-DejaDeploy-Token")
    if not x_dejadeploy_token:
        raise HTTPException(status_code=401, detail="Missing X-DejaDeploy-Token header")

    parsed = parse_unified_diff(body.unified_diff, default_service=body.service or "payments-service")
    service = body.service or (parsed.services_touched[0] if parsed.services_touched else "payments-service")
    pr = PullRequest(
        pr_number=body.pr_number,
        title=body.title,
        author=body.author,
        service=service,
        base_branch=body.base_branch,
        created_at=body.created_at or datetime.now(timezone.utc).isoformat(),
        unified_diff=body.unified_diff,
    )
    return await analyze_pr(pr=pr, memory_enabled=body.memory_enabled, session=session)
