# DéjàDeploy — Video Recording & Judge Demo Guide

## 0. Plain-English Explanation (Zero-Domain-Knowledge Guide)

Read this 60-second explanation first so you understand **everything** even if you have never worked in software engineering or DevOps:

### The Everyday Analogy (Think of a Restaurant Kitchen)
Imagine a restaurant where **every time a chef turns the oven up to 500°F without opening the exhaust vent, the kitchen fills with smoke and shuts down for 45 minutes**.
- A **new chef** joins two months later and wants to turn the oven to 500°F for the Friday dinner rush.
- A **normal checklist** only checks *"Is the oven knob working?"* — it says **"Looks good!"** because it has **no memory** of the past fires.
- **DéjàDeploy** is like a **veteran head chef with a permanent memory notebook (Hindsight)**. The moment the new chef touches that oven knob on a Friday evening, DéjàDeploy shouts:
  > *"STOP! Two times before (Independence Day and Diwali), turning this knob up without opening the exhaust vent shut down the kitchen. Call Ravi (he fixed it both times), open the vent too, and NEVER make this change on a Friday evening!"*

### Plain-English Dictionary of Every Term You Will See on Screen
If a judge or viewer asks what any word on the screen means, here is the 1-line simple meaning:

| Word on Screen | What It Means in Simple English |
|---|---|
| **PayKaro** | A fake Indian payments app (like PhonePe / Paytm) we created so the demo looks like a real company. |
| **Microservice** (`payments-service`, `kyc-service`, etc.) | One small independent part of the app. PayKaro has 5 parts: Payments, Ledger (accounting), Notifications (OTP SMS), Auth (login), and KYC (ID check). |
| **Pull Request (PR #412, PR #415)** | A developer asking permission to merge new code/settings changes into the live app. |
| **Diff** (Red/Green lines on the left) | Shows what changed: **Red (`-`)** is the old setting, **Green (`+`)** is the new setting. |
| **`DB_POOL_MAX`** | How many database connections the Payments app opens at once (like number of checkout lanes). |
| **PgBouncer (`max_client_conn`)** | The "waiting room / traffic cop" in front of the database. If you open 200 lanes in the app (`DB_POOL_MAX: 200`) without making the waiting room bigger (`PgBouncer`), the database chokes and crashes! |
| **Incident (`INC-2041`, `INC-1987`)** | A numbered production crash report. For example, `INC-2041` was a 47-minute crash during Diwali sale. |
| **Postmortem** | The "lesson learned" report written after a crash explaining what broke, why it broke, and who fixed it (`@ravi.k`). |
| **Deploy / Rollback** | **Deploy** = pushing new code live to users. **Rollback** = emergency undo when a deploy breaks the app. (In our data, 3 out of the last 4 Friday evening deploys broke and had to be undone!) |
| **SRE (Site Reliability Engineer)** | The person responsible for keeping the app online and preventing crashes (like `@ravi.k`). |
| **Hindsight (`World` / `Observation` / `Experience` / `Mental Model`)** | The AI memory brain. **World** = raw facts from past crashes; **Observation** = consolidated patterns Hindsight learned on its own; **Experience** = past AI reviews + human feedback; **Mental Model** = a high-level summary sheet per service (who to ask, what breaks it, safe deploy times). |
| **Feedback (`Not relevant`)** | Telling the AI *"Hey, you gave a false alarm here because we already added safety code"* — so next time it stays quiet instead of annoying developers. |

---

## 1. Deep Walkthrough With Examples (What Is the Use of DéjàDeploy?)

### Why Does This Project Exist?
In real tech companies, engineers change code and configuration files every day. Sometimes a small 1-line setting change crashes the live app (an **outage**). Engineers fix it and write a **postmortem** ("lessons learned" report).

**The real-world problem:** 2–6 months later, another developer opens a **Pull Request (PR)** with a very similar 1-line change:
- They didn't see the old postmortem (or the engineer who fixed it left the company).
- Automated tests only check if the code *compiles* — not whether it caused a production crash 3 months ago.
- Stateless AI code reviewers only read the few lines in front of them and say: *"Looks fine, consider adding tests."*
- **Result:** The exact same outage ships to production a second time.

**What DéjàDeploy does:** Before code is merged, DéjàDeploy reads the PR diff, searches **Hindsight** (its persistent memory of past crashes, deploys, and engineer feedback), and warns the team **with receipts**.

### Concrete Example #1 — Stopping a Repeat Outage (`PR #412`)
In **PayKaro** (our demo Indian UPI app), two systems talk to each other:
- **`payments-service`** (handles UPI payments)
- **`PgBouncer` + `Postgres`** (the database waiting-room and database)

**What happened in the past (stored in Hindsight memory):**
- **Aug 15 (`INC-1987`):** Ahead of the Independence Day sale, `sneha.p` raised `DB_POOL_MAX` from `50 → 100` without raising `PgBouncer` `max_client_conn`. UPI payments failed for **31 minutes** (`38,400` failed requests). SRE **`@ravi.k`** fixed it.
- **Oct 20 (`INC-2041`):** Ahead of the Diwali sale, `arjun.n` made the exact same mistake (`DB_POOL_MAX` `80 → 150` without touching `PgBouncer`). UPI crashed for **47 minutes** (`~1.2 lakh` failed transactions, `Rs 18.4 Cr` delayed). **`@ravi.k`** fixed it again.
- **Friday Evening Pattern:** Across 6 months of deploys, **3 of the last 4 Friday evening deploys** (`>= 17:00 IST`) on `payments-service` broke production and had to be **rolled back**.

**Now `PR #412` opens on Friday at 6:30 PM IST (`DB_POOL_MAX: 120 → 200`, PgBouncer untouched):**

| What happens | **Memory OFF** (Stateless AI / Linter) | **Memory ON** (DéjàDeploy + Hindsight) |
|---|---|---|
| **What it sees** | Only the 2 lines changing `120` to `200`. | The diff **plus** 6 months of crashes, deploys, and resolvers. |
| **Risk Verdict** | **`LOW`** (Score ~17/100) | **`CRITICAL`** (Score ~87/100) |
| **Advice given** | *"Looks reasonable, consider adding tests."* | **Matches `INC-2041` & `INC-1987`!** Raising `DB_POOL_MAX` without raising PgBouncer `max_client_conn` caused 2 major outages. |
| **Who to ping** | Nobody | **`@ravi.k`** (resolved both past outages) |
| **Timing advice** | None | **Do NOT deploy Friday evening** — schedule Monday 11:00 IST. |

### Concrete Example #2 — Smart Memory, Not Paranoid (`PR #414` & `PR #415`)
1. **Harmless changes stay `LOW` (`PR #414`):** `PR #414` only edits `README.md` and a startup log line in `ledger-service`. Even with all 25 past incidents in memory, DéjàDeploy checks whether the actual changed files or config keys match past crashes — since they don't, `PR #414` stays **`LOW`**.
2. **Learning from human feedback (`PR #415`):**
   - Past crash **`INC-1994`**: Raising `MAX_UPLOAD_MB` (`10 → 50`) in `kyc-service` overloaded workers and caused S3 `503 SlowDown` errors.
   - Now **`PR #415`** raises `MAX_UPLOAD_MB` (`10 → 20`) **AND** enables `USE_PRESIGNED_S3_MULTIPART: true` (direct upload to S3, bypassing workers).
   - First analysis warns about `INC-1994`. An engineer clicks **Not relevant** and enters *"Presigned S3 multipart upload is enabled."* DéjàDeploy saves that to Hindsight's `paykaro-feedback` bank.
   - Re-analyzing `PR #415` suppresses the warning and drops risk to **`LOW`** — while still catching future PRs that raise `MAX_UPLOAD_MB` *without* presigned uploads.

### How All 5 Pages of the App Fit Together
1. **Dashboard (`/`):** Global Memory ON/OFF toggle, live memory counters across 7 Hindsight banks, **"Replay 6 months of history"** (`Jun → Nov`), and open PRs.
2. **PR Review (`/pr/[n]`):** Side-by-side **Memory OFF vs ON** comparison, **"Why?"** evidence drawer (`INC-2041 → DB_POOL_MAX → PR #412`), and 👍/👎 feedback buttons.
3. **Incidents (`/incidents`):** Paste any new Markdown postmortem → **Incident Scribe** extracts structured facts and retains them into Hindsight immediately.
4. **Services (`/services/[id]`):** Hindsight **Mental Models** (*What breaks it*, *Go-to people*, *Safe deploy windows*) + monthly outage chart.
5. **Memory Explorer (`/memory`):** Searchable view of raw `world`, `experience`, and `observation` memories across all 7 banks.

> **One-Sentence Takeaway for Judges:** *"Without Hindsight, an AI code reviewer has amnesia — it judges every PR like it's Day 1. With DéjàDeploy, your team's production outages, deploy history, and engineer feedback become active institutional memory that stops repeat outages before they merge."*

---

## 2. Complete Project Cheat Sheet (Technical Reference)

- **Project Name:** **DéjàDeploy**
- **Pitch Line:** *"Every outage teaches your team a lesson — and then they forget it. DéjàDeploy makes sure the same mistake never ships twice."*
- **What Problem It Solves:** Normal linters and stateless AI code reviewers look at a PR diff in isolation and say *"Looks good, consider adding tests."* They don't remember that changing `DB_POOL_MAX` without updating PgBouncer crashed production twice before, or that 3 of the last 4 Friday evening deploys on `payments-service` were rolled back.
- **Target Scenario (PayKaro):** A fictional Indian UPI payments startup with **5 microservices** (`payments-service`, `ledger-service`, `notification-service`, `auth-service`, `kyc-service`), **10 engineers**, **300 commits**, **180 deploys**, **25 production incidents/postmortems** (`Jun 2026 → Nov 2026`), and **4 demo PRs** (`#412`, `#413`, `#414`, `#415`).
- **Tech Stack:**
  - **Memory:** Hindsight Cloud (`https://api.hindsight.ai`) via `hindsight-client` (`create_bank`, `retain`, `retain_batch`, `recall`, `reflect`, `list_memories`, mental models)
  - **Backend:** Python 3.12, FastAPI, SQLModel/SQLite, Uvicorn (`http://127.0.0.1:8000`)
  - **LLM Layer:** Groq / OpenRouter JSON-safe client with retry, schema repair, fallback model, and deterministic degraded fallback
  - **Frontend:** Next.js 14 (App Router), TypeScript, Tailwind CSS, Recharts, Framer Motion (`http://localhost:3000`)
  - **CI/CD:** GitHub Action (`.github/workflows/dejadeploy.yml`) posting risk comments on real PRs via `POST /analyze`
- **How Hindsight Memory Works (25% of Judge Score!):**
  1. **7 Memory Banks:** 5 per-service banks (`paykaro-svc-payments-service`, etc.), 1 org-wide bank (`paykaro-org` for cross-service patterns, deploy-window outcomes, and who resolved what), and 1 feedback bank (`paykaro-feedback`).
  2. **Retain (`aretain` / `aretain_batch`):** Stores incidents + postmortems, deploys (with day/hour/outcome), config commits, agent experience, and human feedback verdicts with idempotent `document_id`s.
  3. **Recall (`arecall`):** Runs parallel targeted queries per PR for changed config keys, changed files, past incident resolvers, deploy-window outcomes (e.g., Friday evening), and prior reviewer feedback overrides.
  4. **Reflect (`areflect`) & Mental Models:** Synthesizes bank-grounded risk opinions and maintains 3 mental models per service (*What breaks it*, *Go-to people*, *Safe deploy windows*).
  5. **Safety Guards:**
     - **Hallucination Guard:** Strips any `INC-xxxx` ID not genuinely present in recalled Hindsight memories.
     - **Feedback Suppression:** Learns from human `"Not relevant"` feedback (while checking that the stated safeguard is actually present in the diff).
     - **Memory OFF Mode:** Bypasses Hindsight without deleting data for an instant before/after comparison.

---

## 3. How This Maps to the PDF Judging Criteria

| PDF Criteria | Weight | What You Must Show & Say in the Video |
|---|---|---|
| **Innovation** | **30%** | Not another chatbot — it's an autonomous pre-merge SRE reviewer combining Engineering Code Review, Incident Response, and DevOps Pipeline memory. |
| **Use of Hindsight Memory** | **25%** | Show the clear **Before (Memory OFF = generic LOW)** vs **After (Memory ON = CRITICAL citing INC-2041 & INC-1987)**, the **Jun→Nov learning curve**, the **"Why?" Memory Panel**, **Mental Models**, and **Feedback learning on PR #415**. |
| **Technical Implementation** | **20%** | Mention 7 Hindsight banks, parallel recall fan-out, deterministic + LLM blended risk scoring, Hallucination Guard, JSON repair/fallback, SSE streaming, and GitHub Action CI integration. |
| **User Experience** | **15%** | Walk smoothly through the dark SRE Console (`http://localhost:3000`), side-by-side compare view, animated replay timeline, and clickable evidence drawer. |
| **Real-world Impact** | **10%** | Explain why startups happily pay $50+/month to prevent a single 47-minute UPI outage (like INC-2041), and show `.github/workflows/dejadeploy.yml` for instant real-repo adoption. |

---

## 4. Pre-Recording Setup (Do This BEFORE Hitting Record)

### Step A — Make sure both servers are running
Open two PowerShell terminals inside `C:\Users\azureuser\.gemini\antigravity\scratch\dejadeploy`:

**Terminal 1 (Backend on Port 8000):**
```powershell
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Terminal 2 (Frontend on Port 3000):**
```powershell
cd frontend
npm run dev
```

*(Quick check: open `http://127.0.0.1:8000/health` — it should show `"status":"ok"` and `"hindsight_reachable":true`.)*

### Step B — Prepare your browser tabs
1. Open **Google Chrome / Edge** at **1920×1080** (or 1280×720) so text is crisp and readable.
2. Go to **http://localhost:3000**.
3. **Important:** Click **Reset Memory** (top-right button in the navbar) and wait until it finishes (`Memory banks reset to empty state.`).
   - *Why?* Starting from `0 memories` lets you show the dramatic before/after learning curve live!
4. Click the **Memory ON/OFF** pill in the top-right so it reads **Memory OFF**.
5. *(Optional)* Have `.github/workflows/dejadeploy.yml` open in VS Code in the background if you want to flash it for 3 seconds at the end.
6. Turn on your screen recorder (OBS / Loom / Windows Game Bar) and start recording!

---

## 5. Exact Step-by-Step Video Script (0:00 to 3:00)

Read the **SAY:** text clearly at a calm pace while doing the **CLICK / DO:** actions on screen.

---

### SCENE 1 — Hook & Problem Statement (0:00 – 0:25)
- **SCREEN:** `http://localhost:3000` (Dashboard, showing `0` Memories Stored and `Memory OFF`).
- **CLICK / DO:**
  - Hover your cursor over the headline: *"DéjàDeploy — your team never ships the same outage twice"*.
  - Point briefly at the 4 stats cards (`0` Memories Stored) and the **PR #412** card at the bottom.
- **SAY:**
  > "Every production outage teaches an engineering team a painful lesson — and three months later, a developer opens a pull request and ships the exact same mistake again.  
  > This is **DéjàDeploy**, a PR-time AI reliability reviewer powered by **Hindsight** persistent memory. We're looking at **PayKaro**, an Indian UPI payments startup with 5 microservices. Watch how DéjàDeploy goes from a generic code reviewer to a senior SRE that remembers every past outage."

---

### SCENE 2 — The "Before" Baseline: Memory OFF on PR #412 (0:25 – 0:55)
- **SCREEN:** Click **Open PR Review** on **PR #412** (`payments: increase DB_POOL_MAX to 200 for Big Billion Days`) → URL is `http://localhost:3000/pr/412`.
- **CLICK / DO:**
  1. Point at the diff on the left: highlight `- DB_POOL_MAX: 120` → `+ DB_POOL_MAX: 200` (notice PgBouncer is **not** changed).
  2. Confirm the top-right navbar pill says **Memory OFF**.
  3. Click the green **Analyze (Memory OFF)** button.
  4. When the result card loads, point at the **LOW** badge and the generic summary.
- **SAY:**
  > "Here is **PR #412**. It bumps `DB_POOL_MAX` from 120 to 200 in `payments-service`, opened on a Friday evening at 6:30 PM IST.  
  > Right now **Memory is OFF**. When I click Analyze, the AI only sees this diff in isolation — so it gives a **LOW RISK** score and generic advice: *'Looks reasonable, consider adding tests.'* A stateless AI reviewer would approve this and cause an outage."

---

### SCENE 3 — Teaching the Agent: Replay 6 Months of History (0:55 – 1:30)
- **SCREEN:** Click **Dashboard** in the top navbar → URL is `http://localhost:3000`.
- **CLICK / DO:**
  1. Click the top-right pill so it turns green and says **Memory ON**.
  2. Click the bright green **Replay 6 months of history** button.
  3. Do **not** click away — let the `Jun 2026 → Jul → Aug → Sep → Oct → Nov 2026` boxes light up one by one and watch the **Memories Stored**, **Observations**, and **Incidents Learned** numbers grow, and point at the streaming log (`INC-1987`, `INC-2041`, `INC-2077`).
- **SAY:**
  > "Now let's switch **Memory ON** and click **Replay 6 months of history**.  
  > Over Server-Sent Events, DéjàDeploy ingests 6 months of PayKaro's production history — config commits, 180 deploy outcomes, and 25 incident postmortems — into **7 Hindsight Cloud memory banks**: one bank per microservice, an organization-wide bank for deploy-window and resolver patterns, and a reviewer-feedback bank.  
  > Hindsight extracts world facts and consolidates observations in real time, and refreshes each service's mental models when replay finishes."

---

### SCENE 4 — The "After" Proof: Compare OFF vs ON + "Why?" Memory Panel (1:30 – 2:10)
- **SCREEN:** Click **Open PR Review** on **PR #412** → URL is `http://localhost:3000/pr/412`.
- **CLICK / DO:**
  1. Click **Compare OFF vs ON** (top right of the PR header).
  2. Wait a couple seconds for both cards to appear side-by-side:
     - Left card: **Memory OFF (Generic Baseline)** → `LOW`.
     - Right card: **Memory ON (Hindsight Learned)** → `HIGH` or `CRITICAL`.
  3. Point your mouse at:
     - The **Similar Incidents** chips: `INC-2041` and `INC-1987`.
     - The **Suggested Reviewers** chip: `@ravi.k`.
     - The **Deploy window advice** box (warning against Friday evening deploys).
     - The **Suggested fix** box (raise PgBouncer `max_client_conn`).
  4. Now click the **Why?** button on the right card.
  5. In the slide-out **Hindsight Memory Panel**, point at the **Causal Evidence Chain** (`INC-2041 → DB_POOL_MAX → PR #412`), the **Hindsight Reflect Synthesis**, and scroll down to show recalled memories grouped by query with `world` / `observation` / `experience` badges.
  6. Close the drawer (`X` button).
- **SAY:**
  > "Now let's re-run **PR #412** with **Compare OFF vs ON**. Look at the difference side-by-side:  
  > Without memory, it's **LOW**. With Hindsight memory, it jumps to **CRITICAL RISK**.  
  > DéjàDeploy recalls **INC-2041** from the Diwali sale and **INC-1987** from the Independence Day sale — both caused by raising `DB_POOL_MAX` without raising PgBouncer `max_client_conn`. It gives the exact fix, tags **`@ravi.k`** who resolved both outages, and warns **not to deploy on Friday evening** because 3 of the last 4 Friday payments deploys rolled back.  
  > Clicking **Why?** opens the Hindsight evidence drawer showing the causal chain, `reflect` synthesis, and every recalled `world`, `observation`, and `experience` memory. In code, a **hallucination guard** also strips any incident ID not actually returned by Hindsight."

---

### SCENE 5 — Human Feedback Loop: The Agent Learns From You (2:10 – 2:40)
- **SCREEN:** Click **Dashboard** → Click **Open PR Review** on **PR #415** (`kyc: raise MAX_UPLOAD_MB from 10 to 20 with presigned S3 multipart enabled`) → URL is `http://localhost:3000/pr/415`.
- **CLICK / DO:**
  1. Ensure navbar says **Memory ON**.
  2. Click **Analyze (Memory ON)** → It flags a warning citing `INC-1994`.
  3. On that warning card, click **Not relevant**.
  4. In the text box that opens, type: `Presigned S3 multipart upload is already enabled in this PR`
  5. Click **Submit**. (You will see *"Saved 'not_relevant' to Hindsight"*).
  6. Click **Analyze (Memory ON)** one more time.
  7. Point at the updated card: the warning now says **SUPPRESSED BY FEEDBACK** and the risk level drops to **LOW**.
- **SAY:**
  > "To be useful in production, an agent must also learn from human feedback so it doesn't spam false positives.  
  > On **PR #415**, DéjàDeploy warns about an older KYC upload incident (`INC-1994`). But this PR already enables `USE_PRESIGNED_S3_MULTIPART: true`.  
  > I click **Not relevant**, give the reason, and submit — retaining that verdict into Hindsight's `reviewer_feedback` memory. When I re-analyze immediately, DéjàDeploy suppresses the warning and drops risk to **LOW**. And if a future PR touches `MAX_UPLOAD_MB` *without* presigned uploads, our safeguard check still catches it."

---

### SCENE 6 — Incident Scribe, Mental Models & Real-World GitHub Action (2:40 – 3:05)
- **SCREEN:**
  1. Click **Incidents** in the top navbar (`/incidents`).
     - Click **Load sample postmortem** → click **Extract Facts & Retain to Hindsight** → point at `Retained to Hindsight ✓` and the extracted facts preview.
  2. Click **Services** in the top navbar (`/services/payments-service`).
     - Point at the 3 Hindsight **Mental Models** cards (*What breaks payments-service*, *Go-to people*, *Safe deploy windows*) and the **Incidents Over Time** bar chart.
  3. *(Optional)* Click **Memory Explorer** (`/memory`) for 2 seconds to show filtering by bank/type/search.
  4. *(Optional)* Briefly show `.github/workflows/dejadeploy.yml` or say the closing line directly from `/services/payments-service`.
- **SAY:**
  > "New outages feed straight back into the loop: pasting any Markdown postmortem on the **Incidents** page runs **Incident Scribe** to extract structured facts and retain them in Hindsight.  
  > On the **Services** page, Hindsight **Mental Models** summarize what breaks each service, who to ping, and safe deploy windows, alongside incident trends over time.  
  > And in production, our GitHub Action workflow runs on every pull request, posts `git diff` to `/analyze`, and drops this exact risk review directly onto the GitHub PR — giving teams institutional memory for less than the cost of a single outage. Thank you!"

---

## 6. Quick Answers If Judges Ask Tough Questions (Live Demo Q&A)

1. **"What if the LLM hallucinates a fake incident ID like `INC-9999`?"**
   - *Answer:* We have a deterministic `apply_hallucination_guard()` in `backend/app/services/risk_scoring.py` that intersects all cited IDs against incident IDs actually present in the recalled Hindsight memories and strips anything ungrounded.
2. **"What if a PR is harmless (like updating a README)?"**
   - *Answer:* You can test **PR #414** live! Our scorer filters recalled memories to changed files and config keys (`extract_change_relevant_memories`), so PR #414 stays **LOW** even with full memory ON.
3. **"What if Hindsight or the LLM API rate-limits or goes down during a deploy?"**
   - *Answer:* Our `JsonLLMClient` (`backend/app/llm/groq_client.py`) retries with exponential backoff, runs a JSON schema repair prompt on malformed JSON, switches to a fallback model, and returns a valid `status: "degraded"` report instead of crashing CI/CD.
4. **"How do you prevent duplicate memories if replay runs twice?"**
   - *Answer:* Every retained incident, deploy, commit, and feedback uses a deterministic `document_id` (e.g., `INC-2041`, `DEP-1002`), making retention idempotent.

---

## 7. Final Submission Checklist (From the Hackathon PDF)

Before submitting on the hackathon portal:
- [x] **GitHub Security Check:** Real keys are kept locally in `.env` (ignored by `.gitignore`), and `.env.example` contains only safe placeholders.
- [x] **GitHub Repository:** Clean repo with `README.md`, `docs/architecture.md`, `docs/hindsight-usage.md`, `docs/demo-script.md`, and passing tests (`cd backend; .venv\Scripts\python.exe -m pytest -v` → 11/11 passed).
- [ ] **Demo Video:** Recorded following Sections 4 & 5 above (under 3 minutes).
- [ ] **Band AI Desktop:** Per PDF Page 2 (*"Participants must also download and use Band AI desktop: https://www.band.ai"*), make sure Band AI Desktop is installed on your machine.
- [ ] **Content Deliverables (PDF Page 8):** Complete the required **Article**, **Social Media post**, and **Video** per the official Hackathon Content Guide.
