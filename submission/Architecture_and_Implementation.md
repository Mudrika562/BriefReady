# BriefReady — Architecture and Implementation

**Team:** Team Cipher  
**Product:** BriefReady — Expectation Alignment Engine  
**Repository:** https://github.com/Mudrika562/BriefReady  
**Backend API Deployment:** https://briefready-api-sqyy.onrender.com  

---

## 1. Architectural Philosophy

BriefReady is intentionally designed as a **structured, evidence-traceable alignment engine**—not a conversational chatbot. It enforces strict separation across three boundaries:

1. **Source Evidence:** Exact verbatim quotes extracted from the user's pasted client request.
2. **AI-Generated Possibilities:** Plausible interpretations generated for ambiguous phrases, permanently locked as `is_confirmed: false` until a human confirms them.
3. **Human-Confirmed Commitments:** Requirements and brief items explicitly marked `confirmed_by_client` by the user.

---

## 2. Technology Stack

| Layer | Technology | Role |
| :--- | :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Lucide React | 6-stage interactive workflow, split-view source highlighter, local workspace persistence, hash routing |
| **Backend API** | Python 3.14, FastAPI, Uvicorn, httpx | Staged analysis orchestration, REST API, CORS & input validation |
| **Schema & Validation** | Pydantic v2 + Custom Deterministic Validator (`validator.py`) | Strict request/response contracts, verbatim substring quote verification, explainable Risk Radar scoring |
| **AI Providers & Fallback** | Gemini API (`gemini-2.5-flash`) / OpenAI API (`gpt-4o-mini`) + Deterministic Engine (`demo_engine.py`) | Live structured JSON extraction with automatic deterministic fallback on failure/missing keys |
| **Testing** | Pytest, FastAPI TestClient, Playwright (Headless Chrome) | Automated backend/contract tests + full-stack browser verification |
| **Deployment** | Vercel (Frontend config) + Render (`render.yaml` Backend) | Separated static SPA frontend and Python FastAPI backend |

---

## 3. System Data Flow

```text
[1. Client Request Input (React UI)]
          │  POST /api/analyze (request_text, use_demo, sample_id)
          ▼
[2. FastAPI Validation (AnalyzeRequest)]
          │  Rejects empty / whitespace-only / <15 char / >15,000 char inputs (422)
          ▼
[3. Provider Resolution (ai_pipeline.py)]
          ├── Demo Mode / No Key ──────────────────────┐
          └── Live AI (Gemini / OpenAI)                │
                ├── Stage 1: Extract & Classify        │
                ├── Stage 2: Interpretation Lab        │
                └── On timeout/error/malformed JSON ───┼──► [Deterministic Demo / Fallback Engine]
          │                                            │
          ▼◄───────────────────────────────────────────┘
[4. Deterministic Guardrails & Prioritization (validator.py)]
          ├── Strip source_quote from all Missing items
          ├── Verify Confirmed/Unclear quotes against original text
          ├── Downgrade unverified Confirmed items -> Unclear
          ├── Lock all InterpretationOption.is_confirmed = False
          └── Score Risk Radar (1–100) with explicit score_factors & consequences
          │
          ▼
[5. Interactive Review & Brief Compilation (POST /api/brief/generate)]
          ├── Human edits wording, confirms interpretations, or flags "Awaiting confirmation"
          └── Confirmed items -> Agreed Scope; Unresolved -> "To be confirmed"
          │
          ▼
[6. Scope Guard Protection (POST /api/scope-guard/compare)]
          └── Compares follow-up client message against baseline requirements & brief,
              attaching dual evidence (follow-up quote + baseline status/evidence) with auto_approved=false
```

---

## 4. Backend Module Breakdown

- `backend/app/main.py`: FastAPI entry point, `.env` loading, CORS configuration (`ALLOWED_ORIGINS` + `ALLOWED_ORIGIN_REGEX`), and endpoints (`/api/health`, `/api/samples`, `/api/analyze`, `/api/brief/generate`, `/api/scope-guard/compare`).
- `backend/app/schemas.py`: Pydantic v2 data models (`RequirementItem`, `InterpretationLabItem`, `RiskRadarItem`, `RiskScoreFactor`, `BriefResponse`, `ScopeCompareResponse`) and custom `@field_validator` guards.
- `backend/app/ai_pipeline.py`: Staged LLM orchestration for Gemini and OpenAI, fenced-JSON cleanup, and automatic fallback to deterministic logic when Live AI fails or times out.
- `backend/app/demo_engine.py`: Curated scenarios (`saas-portal`, `bakery-ecommerce`, `fitness-mvp`) plus multi-trigger heuristic ambiguity extraction, sentence deduplication, and low-signal detection for arbitrary custom requests.
- `backend/app/validator.py`: Deterministic verbatim quote verification, automatic downgrading of unsupported claims, and explainable 4-criterion Risk Radar scoring + Clarification Question ranking.
- `backend/app/brief_builder.py`: Deterministic Brief & Deliverables Checklist compiler and dual-evidence Scope Guard comparator.
- `backend/app/samples.py`: Three realistic client discovery requests with matching Scope Guard follow-up messages.

---

## 5. Frontend Module Breakdown

- `frontend/src/App.tsx`: Orchestrates the 6-tab workflow (`#input`, `#analysis`, `#lab`, `#questions`, `#brief`, `#scope-guard`), URL hash sync (for browser Back/Forward navigation), `localStorage` persistence, and API offline/retry handling.
- `frontend/src/api.ts`: Typed `fetch` wrapper with cold-start-resilient `65s`/`75s` `AbortController` timeouts, automatic one-time retry on idempotent GET bootstrap requests, and user-friendly error normalization.
- `frontend/src/components/SourcePanel.tsx`: Pinned read-only view of the original client request with live substring highlighting.
- `frontend/src/components/AnalysisView.tsx`: Displays KPIs, conflicts, filterable Confirmed/Unclear/Missing cards, inline editing, live Risk Radar with expandable score criteria & consequences, and Validation Audit.
- `frontend/src/components/InterpretationLabView.tsx`: Highlights ambiguous phrases inside source quotes, contrasts options with Deliverable Impact, and supports Confirm / Ask Client First / Reset actions.
- `frontend/src/components/QuestionsView.tsx`: Risk-ordered clarification questions with inline editing, resolution badges, clipboard copy, and `.txt` export.
- `frontend/src/components/BriefView.tsx`: Editable brief metadata, Brief Readiness meter, deliverables checklist with source quotes, Markdown copy/download, and print export.
- `frontend/src/components/ScopeGuardView.tsx`: Agreed-baseline context bar, follow-up comparator, dual-evidence cards, manual review decisions, and copyable Client Impact Reply.
