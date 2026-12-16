# DéjàDeploy

> **"Every outage teaches your team a lesson — and then they forget it. DéjàDeploy makes sure the same mistake never ships twice."**

DéjàDeploy is a PR-time AI reliability reviewer powered by **Hindsight** memory and **Groq / OpenRouter** LLMs. It remembers past production outages, links each incident back to the code/config change that caused it, and warns engineers before similar mistakes ship again.

---

## Problem → Solution

- **Without Memory:** Generic PR review (*"Looks fine, consider adding unit tests."*).
- **With Hindsight Memory:** *"HIGH RISK. Raises `DB_POOL_MAX` in `payments-service`. Matches `INC-2041` (Diwali sale, 47 min UPI outage) and `INC-1987`. Also raise PgBouncer `max_client_conn`. Suggested reviewer: `@ravi.k`. Avoid Friday evening deploy."*

---

## Architecture

```mermaid
flowchart LR
    GH[GitHub PR] -->|Action: git diff| API[FastAPI Backend]
    UI[Next.js SRE Console] <-->|REST + SSE| API
    API <-->|retain / recall / reflect / mental models| HS[(Hindsight Cloud)]
    API -->|JSON + repair + fallback| LLM[Groq / OpenRouter]
    API <-->|analyses & feedback| DB[(SQLite)]
    PM[Postmortem MD] -->|Incident Scribe| HS
```

See [docs/architecture.md](docs/architecture.md) for full details.

---

## How Hindsight Memory Is Used

1. **Multi-bank topology:** Per-service banks (`paykaro-svc-<service>`), an org-wide pattern bank (`paykaro-org`), and a reviewer feedback bank (`paykaro-feedback`).
2. **Retain:** Synthetic & live postmortems, deploy outcomes, config commits, agent experiences, and human feedback verdicts are retained with idempotent `document_id`s.
3. **Recall:** Parallel fan-out queries across config keys, changed files, incident resolvers, deploy-window outcomes, and feedback overrides.
4. **Reflect & Mental Models:** `areflect` synthesizes pre-merge opinions; 3 mental models per service (`What breaks it`, `Go-to people`, `Safe deploy windows`) power `/services/[id]`.
5. **Memory OFF Baseline:** Toggling `Memory OFF` bypasses Hindsight without deleting data for live before/after comparison.

See [docs/hindsight-usage.md](docs/hindsight-usage.md) for the complete specification.

---

## Quickstart

### 1. Configure `.env`
Copy `.env.example` to `.env` and fill in your credentials:
- **Hindsight Cloud:** Get an API key from [ui.hindsight.vectorize.io](https://ui.hindsight.vectorize.io) (Connect page; promo code `MEMHACK1218` in Billing).
- **LLM:** Add `GROQ_API_KEY` (`openai/gpt-oss-120b`, fallback `qwen/qwen3-32b`) or `OPENROUTER_API_KEY`.

### 2. Generate Synthetic Data & Run
```bash
make data
make dev-backend   # Terminal 1 (http://localhost:8000)
make dev-frontend  # Terminal 2 (http://localhost:3000)
```

### 3. Run Tests
```bash
make test
```

---

## GitHub Action Setup & Real-World Usage (Step-by-Step for Your Own Repos)

Anyone can adopt DéjàDeploy for their own personal project, startup, or engineering team in 6 steps:

### Step 1 — Deploy or Run the DéjàDeploy Server
1. Clone this repository and copy `.env.example` to `.env`.
2. Set your own organization name and webhook secret in `.env`:
   ```env
   HINDSIGHT_API_URL=https://api.hindsight.ai
   HINDSIGHT_API_KEY=<your-hindsight-key>
   GROQ_API_KEY=<your-groq-key>            # or OPENROUTER_API_KEY
   DEJADEPLOY_ORG=yourcompany              # isolates banks: yourcompany-svc-*, yourcompany-org, yourcompany-feedback
   DEJADEPLOY_WEBHOOK_TOKEN=<strong-random-token>
   ```
3. Run locally (`make dev-backend` + `make dev-frontend`, or `docker compose up --build`) and expose port `8000` via `ngrok http 8000` — or deploy [`backend/`](backend/) to Render, Railway, Fly.io, or AWS ECS.

### Step 2 — Register Your Own Services (Optional for Custom Repos)
- Add your microservice names to `DEFAULT_SERVICES` in [`backend/app/memory/banks.py`](backend/app/memory/banks.py).
- Add path/config keyword rules to `SERVICE_KEYWORDS` in [`backend/app/services/diff_parser.py`](backend/app/services/diff_parser.py) so DéjàDeploy automatically routes diffs to the right service memory bank.

### Step 3 — Seed Your Past Outages & Postmortems (Day-1 Memory)
Open **`http://localhost:3000/incidents`** (or call `POST /incidents`) and paste your team's existing Markdown postmortems:
```markdown
# INC-101: Database pool exhaustion during traffic spike
- **Severity:** SEV1
- **Service:** `payments-service`
- **Resolved By:** `@your.handle`

## Root Cause
Raised `DB_POOL_MAX` without updating PgBouncer `max_client_conn`.

## Resolution
Increased PgBouncer `max_client_conn` proportionally and rolled back Friday deploy.
```
**Incident Scribe** extracts structured facts and retains them into Hindsight immediately so every future PR knows your history from Day 1.

### Step 4 — Connect Any GitHub Repository
1. Copy [`.github/workflows/dejadeploy.yml`](.github/workflows/dejadeploy.yml) into `.github/workflows/dejadeploy.yml` in your target GitHub repository.
2. In your repo's **Settings → Secrets and variables → Actions**, add two secrets:
   - `DEJADEPLOY_PUBLIC_URL` — your hosted backend URL (e.g. `https://<your-id>.ngrok-free.app` or `https://dejadeploy.yourcompany.com`)
   - `DEJADEPLOY_WEBHOOK_TOKEN` — matching `DEJADEPLOY_WEBHOOK_TOKEN` in `.env`
3. Open a pull request — the workflow runs `git diff origin/${{ github.base_ref }}...HEAD`, calls `POST /analyze`, and posts/updates a single PR review comment with the risk badge, warnings, suggested fixes, similar past incidents, `@suggested_reviewers`, and deploy-window advice.

### Step 5 — Check Local Uncommitted Changes Before `git push` (CLI)
From any local git repo on your machine, send your `git diff` directly to `POST /analyze`:
```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -H "X-DejaDeploy-Token: <your-token>" \
  -d "$(jq -n --arg diff "$(git diff)" '{pr_number: 1, title: "Local pre-push check", author: "dev", unified_diff: $diff, memory_enabled: true}')"
```

### Step 6 — Close the Continuous Learning Loop
- **Suppress false positives:** When a warning doesn't apply (e.g., a new safeguard was added), click **Not relevant** in the UI (`/pr/[n]`) or `POST /analyses/{id}/feedback` with your reason so Hindsight stops repeating it.
- **Feed new outages back in:** Paste every new production postmortem into `/incidents` right after mitigation.
- **Weekly SRE review:** Inspect **`/services/<service>`** to review Hindsight's synthesized **Mental Models** (*What breaks it*, *Go-to people*, *Safe deploy windows*) and monthly incident trends.

---

## Demo & Video Guide

- Click-by-click 7-scene walkthrough: [docs/demo-script.md](docs/demo-script.md)
- Complete demo & recording guide (with plain-English glossary & deep examples): [VIDEO_STEPS.md](VIDEO_STEPS.md)

---

## Tech Stack & Future Roadmap

- **Stack:** Python 3.12, FastAPI, SQLModel/SQLite, `hindsight-client`, Groq / OpenRouter, Next.js 14 (App Router), Tailwind CSS, Recharts, Framer Motion, GitHub Actions.
- **Roadmap:** PagerDuty/Slack live incident ingestion, Jira postmortem sync, Datadog/Grafana SLO correlation, multi-repo dependency graphs, and Band AI multi-agent room coordination (M11).
