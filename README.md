# BriefReady

> **From vague requests to shared understanding.**  
> *Make the unspoken part of the brief visible.*

**BriefReady** is an AI-powered expectation-alignment tool built by **Team Cipher** that converts informal, vague client requests into structured, evidence-backed project briefs—before development begins. BriefReady is deliberately **not a chatbot**; it enforces strict separation between **verbatim source evidence**, **unconfirmed AI interpretations**, and **human-confirmed commitments**.

- **GitHub Repository:** https://github.com/Mudrika562/BriefReady
- **Backend API Deployment (Render):** https://briefready-api-sqyy.onrender.com

---

## 1. Product Overview

Freelancers, designers, and small engineering teams often start work based on informal emails or messages containing vague goals (*"modern, premium website"*, *"simple admin panel"*, *"ASAP"*). When unspoken assumptions diverge from what the client actually expects, teams suffer rework, scope creep, missed deadlines, and disputes.

BriefReady turns one pasted client request into a six-stage review workflow so both sides agree on what is confirmed, what is ambiguous, what is missing, and what carries project risk before committing to scope.

---

## 2. Problem Statement

The core failure in early project discovery is not merely poor writing—it is the hidden gap between what a client intends, what a builder infers, and what both assume has been agreed. Generic AI summarizers worsen this by flattening ambiguity into confident-sounding paragraphs and inventing missing details.

---

## 3. Solution and Intended Users

BriefReady makes uncertainty explicit and traceable:
- **Freelancers & Independent Developers:** Prevent unpaid clarification loops and scope creep with evidence-backed baselines.
- **Designers & Creative Teams:** Compare subjective terms (*"modern"*, *"luxury"*) in Interpretation Lab before investing design hours.
- **Small Agencies & Project Managers:** Prioritize unresolved decisions by impact and track confirmed vs. *"To be confirmed"* scope.
- **First-Time Clients:** Receive clear, non-technical clarification questions without technical jargon.

---

## 4. Complete Feature List

1. **Request Input & Persistent Source Traceability:** Paste custom client requests or load 3 curated scenarios (`SaaS Landing Page & Client Portal`, `Artisan Bakery E-Commerce Store`, `Mobile Fitness Coaching MVP`). The original request stays pinned in a read-only panel with live quote highlighting.
2. **Evidence-Backed Three-State Classification:** Separates requirements into `Confirmed`, `Unclear`, and `Missing`. `Confirmed` and `Unclear` items verify verbatim quotes against the original text; `Missing` items are never given fabricated quotes (`source_quote = null`).
3. **Interpretation Lab (Interpretation Detection):** Detects multiple ambiguous phrases (even within a single dense sentence), highlights the exact ambiguous words in the original quote, explains why the phrasing is ambiguous, contrasts plausible interpretations side-by-side with deliverable & effort trade-offs, and keeps all options unconfirmed until a human confirms or resets them.
4. **Project Risk Radar & Conflict Detection (Risk Identification):** Flags conflicting expectations (e.g., *"ASAP & lightweight"* vs. *"custom portal + admin"*) and ranks unresolved decisions (1–100) using four explainable criteria: gap type, impact level, downstream dependencies, and conflict exposure—complete with explicit consequences and evidence links.
5. **Prioritized Clarification Questions:** Ranks client-ready questions by Risk Radar priority, supports inline editing and checkbox filtering, and exports a formatted email draft via clipboard copy or `.txt` download.
6. **Editable Brief & Deliverables Checklist:** Compiles confirmed scope separately from *"To be confirmed"* open decisions, displays a live Brief Readiness meter, persists edits in browser `localStorage`, and exports Markdown (`.md`), clipboard text, or print view.
7. **Scope Guard (Scope Protection):** Compares follow-up client messages against the agreed brief & baseline, classifying each clause as `Added`, `Modified`, `Conflict`, or `Existing` with dual evidence (follow-up quote + baseline evidence), manual review statuses (`auto_approved: false`), and a copyable Client Impact Reply.
8. **Zero-Key Demo Mode + Resilient Live AI Fallback:** Runs immediately without any API key via the Deterministic Demo Engine, and automatically falls back to deterministic analysis (with transparent UI disclosure) if a configured Gemini or OpenAI request times out or fails.

---

## 5. Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Lucide React |
| **Backend** | Python 3.14, FastAPI, Uvicorn, httpx |
| **Validation & Guardrails** | Pydantic v2 + Deterministic Verbatim Quote & Risk Validator |
| **AI Providers (Optional)** | Google Gemini API (`gemini-2.5-flash`) or OpenAI API (`gpt-4o-mini`) + Built-in Deterministic Engine |
| **Testing** | Pytest, FastAPI TestClient, Playwright (Headless Chrome) |
| **Deployment** | Vercel (Frontend SPA) + Render (`render.yaml` Python Web Service) |

---

## 6. System Architecture

```text
React + TypeScript + Vite (Vercel)
        │  HTTPS REST JSON (/api/*) + 65s/75s cold-start timeouts & GET retry
        ▼
FastAPI + Pydantic v2 (Render: https://briefready-api-sqyy.onrender.com)
        ├── Provider Router (ai_pipeline.py)
        │     ├── Live AI (Gemini / OpenAI) -> Stage 1 Extract -> Stage 2 Interpretation Lab
        │     └── Zero-Key Demo / Automatic Fallback -> demo_engine.py / brief_builder.py
        ▼
Deterministic Guardrail Layer (validator.py)
        ├── Verbatim quote verification & downgrade of unverified Confirmed claims
        ├── Missing-item zero-quote enforcement & is_confirmed=False lock
        └── 4-criterion explainable Risk Radar scoring & Question ranking
```

---

## 7. Frontend Structure

```text
frontend/
├── index.html                        # Entry HTML & SVG favicon
├── package.json                      # React, Vite, Tailwind, TypeScript scripts
├── tailwind.config.js                # Custom palette & typography tokens
├── vercel.json                       # Vercel build & SPA rewrite rules
└── src/
    ├── App.tsx                       # 6-tab workflow, hash routing, localStorage persistence
    ├── api.ts                        # Typed REST client with timeouts & error normalization
    ├── types.ts                      # TypeScript contracts mirroring Pydantic schemas
    ├── utils/clipboard.ts            # Clipboard API + execCommand fallback
    └── components/
        ├── SourcePanel.tsx           # Read-only pinned source text & quote highlighter
        ├── AnalysisView.tsx          # Three-state cards, conflicts, Risk Radar, validation audit
        ├── InterpretationLabView.tsx # Ambiguous phrase highlighting, option comparison & confirmation
        ├── QuestionsView.tsx         # Risk-ranked editable questions & email draft export
        ├── BriefView.tsx             # Brief readiness, editable metadata, checklist, Markdown/Print export
        └── ScopeGuardView.tsx        # Follow-up comparator, dual evidence & manual review controls
```

---

## 8. Backend Structure

```text
backend/
├── pyproject.toml                    # Pytest configuration
├── requirements.txt                  # FastAPI, Uvicorn, Pydantic, httpx, python-dotenv, pytest
├── app/
│   ├── main.py                       # FastAPI app, CORS config, REST endpoints
│   ├── schemas.py                    # Pydantic v2 models & whitespace/length validators
│   ├── ai_pipeline.py                # Gemini/OpenAI orchestration & automatic deterministic fallback
│   ├── demo_engine.py                # Curated scenarios, multi-trigger heuristic analyzer, low-signal guard
│   ├── validator.py                  # Verbatim quote verification, Risk Radar scoring, question ranking
│   ├── brief_builder.py              # Brief compiler & dual-evidence Scope Guard comparator
│   └── samples.py                    # Curated sample client requests & follow-ups
└── tests/
    └── test_pipeline.py              # Automated backend, safeguard, validation & fallback tests
```

---

## 9. Data Flow

1. User pastes a client request or picks a sample (`#input`) and clicks **Analyze Request**.
2. `POST /api/analyze` validates `15–15,000` non-whitespace characters, runs either Live AI or the Deterministic Demo Engine, verifies every `source_quote` verbatim, strips quotes from `Missing` items, scores Risk Radar items across 4 criteria, and ranks Clarification Questions.
3. User inspects **Analysis & Risk Radar** (`#analysis`), compares options in **Interpretation Lab** (`#lab`), and confirms or flags items as *"Awaiting confirmation"*.
4. User refines and copies **Client Questions** (`#questions`).
5. User customizes metadata/notes in **Editable Brief** (`#brief`), triggering `POST /api/brief/generate` so only `confirmed_by_client` items appear in agreed scope while open items stay marked *"To be confirmed"*.
6. User pastes a follow-up client message in **Scope Guard** (`#scope-guard`), calling `POST /api/scope-guard/compare` to classify changes against the baseline with dual evidence and zero auto-approval.

---

## 10. AI Integration and Deterministic Fallback Behaviour

- **Mode Selection (`AI_PROVIDER`):** Defaults to `auto`. Uses Gemini if `GEMINI_API_KEY` is set, else OpenAI if `OPENAI_API_KEY` is set, else the built-in Deterministic Demo Engine (`demo`). Users can also explicitly toggle **Demo Mode** in the UI.
- **Automatic Graceful Fallback:** If Live AI is active and fails due to timeout, HTTP status error, invalid credentials, or malformed/invalid JSON, BriefReady automatically falls back to deterministic analysis, sets `fallback_triggered = true` and `mode = "demo"`, and displays an honest banner explaining why fallback was used—never disguising deterministic output as AI output.

---

## 11. Environment Variable Configuration

Copy `.env.example` to `backend/.env` (or configure in Render/Vercel dashboards). **Never commit `.env` or real keys.**

| Variable | Side | Default | Purpose |
| :--- | :--- | :--- | :--- |
| `AI_PROVIDER` | Backend | `auto` | `auto`, `gemini`, `openai`, or `demo` |
| `GEMINI_API_KEY` | Backend | *(empty)* | Optional Gemini API key for Live AI mode |
| `GEMINI_MODEL` | Backend | `gemini-2.5-flash` | Gemini model ID |
| `OPENAI_API_KEY` | Backend | *(empty)* | Optional OpenAI API key for Live AI mode |
| `OPENAI_MODEL` | Backend | `gpt-4o-mini` | OpenAI model ID |
| `ALLOWED_ORIGINS` | Backend | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed CORS origins |
| `ALLOWED_ORIGIN_REGEX` | Backend | `^https://[a-zA-Z0-9-]+\.vercel\.app$` | Regex for Vercel preview/production origins |
| `VITE_API_URL` | Frontend | *(empty locally)* | Set to Render URL in Vercel (e.g. `https://briefready-api-sqyy.onrender.com`) |

---

## 12. Installation Instructions

Prerequisites: **Python 3.11+** and **Node.js 20+ / npm**.

```bash
git clone https://github.com/Mudrika562/BriefReady.git
cd BriefReady
```

---

## 13. Local Development Instructions

Run the backend in Terminal 1 and the frontend in Terminal 2. Vite proxies `/api/*` automatically to `http://127.0.0.1:8000` in local development.

---

## 14. Backend Startup Instructions

```bash
cd backend
python -m venv .venv

# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Verify health at `http://127.0.0.1:8000/api/health` and interactive OpenAPI docs at `http://127.0.0.1:8000/docs`.

---

## 15. Frontend Startup Instructions

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## 16. Testing Instructions

**Backend Automated Tests (Pytest):**
```bash
cd backend
pytest -v
```

**Frontend TypeScript & Production Build Verification:**
```bash
cd frontend
npm run build
```

See [docs/API.md](docs/API.md) and [submission/Testing_Report.md](submission/Testing_Report.md) for API specifications and recorded test outputs.

---

## 17. Deployment Instructions

### Backend (Render)
1. Deploy as a Python Web Service using `render.yaml` (`rootDir: backend`, `buildCommand: pip install -r requirements.txt`, `startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT`, `healthCheckPath: /api/health`).
2. Set `AI_PROVIDER=auto` and optionally add `GEMINI_API_KEY` or `OPENAI_API_KEY`.
3. Set `ALLOWED_ORIGINS` to include your deployed Vercel URL.

### Frontend (Vercel)
1. Import the repository into Vercel with **Root Directory** = `frontend` and **Framework Preset** = `Vite`.
2. Add environment variable `VITE_API_URL=https://briefready-api-sqyy.onrender.com` (without trailing slash).
3. Deploy and verify `/api/health` connectivity from the live UI.

---

## 18. Known Limitations

- **Single-Browser Persistence:** Saved analyses and brief edits live in browser `localStorage` rather than a multi-user cloud database.
- **Deterministic Heuristic Scope:** When running without an external LLM key on custom text outside the 3 curated samples, extraction relies on deterministic regex/clause heuristics rather than deep semantic inference.
- **English-Language Tuning:** Heuristic ambiguity triggers and sample scenarios are tuned for English project requests.
- **Render Free-Tier Cold Start:** On Render's free plan, the first API request after idle periods can take 20–50 seconds while the container wakes; the frontend waits up to 65–75 seconds, automatically retries initial GET bootstrap calls once, displays a progressive cold-start status message, and prevents duplicate analysis submissions while in flight.

---

## Team Cipher

| Member | Role |
| :--- | :--- |
| **Mudrika Mishra** | AI & Backend Lead (`mudrika.mishra07@gmail.com`) |
| **Kyana Srivastava** | Product & UX Lead |
| **Samriddhi Sarva** | Frontend & Integration Lead |
| **Pragati Sharma** | Research, QA & Documentation Lead |
