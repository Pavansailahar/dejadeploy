"""Helpers to load PayKaro synthetic dataset and demo PRs from disk."""

from __future__ import annotations

import json
from pathlib import Path

from app.config import settings
from app.models.deploy import CommitRecord, Deploy
from app.models.incident import Incident
from app.models.pull_request import PullRequest


def _read_json(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def load_services() -> list[dict]:
    return _read_json(settings.data_dir / "services.json")


def load_engineers() -> list[dict]:
    return _read_json(settings.data_dir / "engineers.json")


def load_commits() -> list[CommitRecord]:
    return [CommitRecord(**c) for c in _read_json(settings.data_dir / "commits.json")]


def load_deploys() -> list[Deploy]:
    return [Deploy(**d) for d in _read_json(settings.data_dir / "deploys.json")]


def load_incidents() -> list[Incident]:
    return [Incident(**i) for i in _read_json(settings.data_dir / "incidents.json")]


def load_postmortem_md(incident_id: str) -> str:
    pm_path = settings.data_dir / "postmortems" / f"{incident_id}.md"
    if pm_path.exists():
        return pm_path.read_text(encoding="utf-8")
    return ""


def load_demo_prs() -> list[PullRequest]:
    pr_dir = settings.data_dir / "demo_prs"
    if not pr_dir.exists():
        return []
    prs: list[PullRequest] = []
    for p in sorted(pr_dir.glob("pr_*.json")):
        prs.append(PullRequest(**json.loads(p.read_text(encoding="utf-8"))))
    prs.sort(key=lambda pr: pr.pr_number)
    return prs


def load_demo_pr(pr_number: int) -> PullRequest | None:
    p = settings.data_dir / "demo_prs" / f"pr_{pr_number}.json"
    if not p.exists():
        return None
    return PullRequest(**json.loads(p.read_text(encoding="utf-8")))
