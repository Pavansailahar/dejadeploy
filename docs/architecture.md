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

1. **Diff Parser (`backend/app/services/diff_parser.py`)**: Extracts modified file paths, touched PayKaro services (supporting multi-service PRs), changed config keys (`DB_POOL_MAX`, `KAFKA_CONSUMER_CONCURRENCY`, etc.), PgBouncer co-changes, and truncates oversized diffs safely.
2. **Hindsight Memory Layer (`backend/app/memory/`)**:
   - `banks.py`: Manages per-service banks (`paykaro-svc-<service>`), org-wide bank (`paykaro-org`), and feedback bank (`paykaro-feedback`).
   - `writers.py`: Converts structured incidents, deploys, commits, analyses, and reviewer feedback into natural-language facts with idempotent `document_id`s.
   - `readers.py`: Executes parallel targeted `arecall` queries across config keys, files, reviewer expertise, deploy timing, and feedback overrides.
   - `mental_models.py`: Maintains 3 synthesized mental models per service (`breaks`, `experts`, `windows`).
3. **Risk Reviewer & Scoring (`backend/app/agents/risk_reviewer.py`, `backend/app/services/risk_scoring.py`)**:
   - Blends LLM judgment (60%) with deterministic historical signals (40%).
   - Applies a **Hallucination Guard** stripping any `INC-xxxx` IDs not grounded in recalled memories.
   - Applies **Feedback Suppression** when prior `not_relevant` feedback matches the service/config keys.
4. **Resilient LLM Client (`backend/app/llm/groq_client.py`)**: Retries transient failures, runs JSON schema repair prompts on malformed outputs, switches to fallback models, and degrades gracefully if providers are unreachable.
5. **SSE History Replay (`backend/app/services/replay.py`)**: Streams 6 months of PayKaro history (`2026-06` to `2026-11`) month-by-month into Hindsight via `retain_batch`, then refreshes service mental models.
