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

## GitHub Action Setup (M9)

1. Expose your local backend via `ngrok http 8000` (or deploy to Render/Railway).
2. In your GitHub repo **Settings → Secrets and variables → Actions**, add:
   - `DEJADEPLOY_PUBLIC_URL` (e.g. `https://<your-id>.ngrok-free.app`)
   - `DEJADEPLOY_WEBHOOK_TOKEN` (matching `.env`)
3. Open a pull request — [`.github/workflows/dejadeploy.yml`](.github/workflows/dejadeploy.yml) computes `git diff origin/${{ github.base_ref }}...HEAD`, calls `POST /analyze`, and posts/updates a single PR review comment.

---

## Demo Script

Follow [docs/demo-script.md](docs/demo-script.md) for the 7-scene click-by-click live demo.

---

## Tech Stack & Future Roadmap

- **Stack:** Python 3.12, FastAPI, SQLModel/SQLite, `hindsight-client`, Groq / OpenRouter, Next.js 14 (App Router), Tailwind CSS, Recharts, Framer Motion, GitHub Actions.
- **Roadmap:** PagerDuty/Slack live incident ingestion, Jira postmortem sync, Datadog/Grafana SLO correlation, multi-repo dependency graphs, and Band AI multi-agent room coordination (M11).
