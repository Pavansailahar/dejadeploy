# DéjàDeploy Architecture

## System Overview

```mermaid
flowchart LR
    GH[GitHub PR / Demo PR] -->|git diff + X-DejaDeploy-Token| API[FastAPI Backend]
    UI[Next.js 14 SRE Console] <-->|REST + SSE| API
    API -->|retain / recall / reflect / mental models| HS[(Hindsight Cloud)]
    API -->|JSON completion + repair + fallback| LLM[Groq / OpenRouter LLM]
    API <-->|analyses, feedback, incidents| DB[(SQLite / SQLModel)]
    PM[Postmortem Markdown] -->|POST /incidents| Scribe[Incident Scribe Agent]
    Scribe -->|aretain_incident| HS
    FB[Reviewer Feedback] -->|POST /analyses/id/feedback| HS
```

## Components

1. **Organization Profile (`backend/app/org_profile.py`, `backend/config/orgs/<org>.yaml`)**: Loads per-org services, routing keywords, high-risk config keys, remediation hints, feedback safeguards, key safeguards, and risky deploy windows from YAML. No PayKaro-specific tables are hardcoded in Python; missing profiles fall back to built-in defaults with a warning.
2. **Diff Parser (`backend/app/services/diff_parser.py`)**: Extracts modified file paths, touched services from the active profile (supporting multi-service PRs), changed config keys, configured safeguards present in added lines, and truncates oversized diffs safely.
3. **Hindsight Memory Layer (`backend/app/memory/`)**:
   - `banks.py`: Manages per-service banks (`<org>-svc-<service>`), org-wide bank (`<org>-org`), and feedback bank (`<org>-feedback`).
   - `writers.py`: Converts structured incidents, deploys, commits, analyses, and reviewer feedback into natural-language facts with idempotent `document_id`s.
   - `readers.py`: Executes parallel targeted `arecall` queries across config keys, files, reviewer expertise, deploy timing, and feedback overrides.
   - `mental_models.py`: Maintains 3 synthesized mental models per service (`breaks`, `experts`, `windows`).
4. **Risk Reviewer & Scoring (`backend/app/agents/risk_reviewer.py`, `backend/app/services/risk_scoring.py`)**:
   - Blends LLM judgment (60%) with deterministic historical signals (40%) using one fixed weighted formula in every mode — no artificial caps or floors. Every response includes a `score_breakdown` for auditability.
   - Applies a **Hallucination Guard** stripping any `INC-xxxx` IDs not grounded in recalled memories.
   - Applies **Feedback Suppression** when prior `not_relevant` feedback matches the service/config keys and the stated safeguard is present in the diff (safeguards are profile-defined).
5. **Resilient LLM Client (`backend/app/llm/groq_client.py`)**: Retries transient failures, runs JSON schema repair prompts on malformed outputs, switches to fallback models, and degrades gracefully if providers are unreachable.
6. **Security Layer (`backend/app/security.py`)**: Constant-time token auth (`DEJADEPLOY_WEBHOOK_TOKEN` for `/analyze`, `DEJADEPLOY_ADMIN_TOKEN` for console/API routes, fail-closed webhook auth), per-IP sliding-window rate limiting, request-body cap, security headers, optional demo endpoint shutdown, and configurable CORS.
7. **SSE History Replay (`backend/app/services/replay.py`)**: Streams the bundled 6-month PayKaro demo history (`2026-06` to `2026-11`) month-by-month into Hindsight via `retain_batch`, then refreshes service mental models. Demo endpoints are protected by the admin token and can be disabled in production.
