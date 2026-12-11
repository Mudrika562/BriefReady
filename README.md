# BriefReady

> **From vague requests to shared understanding.**  
> *Make the unspoken part of the brief visible.*

**BriefReady** is an AI-powered Expectation Alignment Engine developed by **Team Cipher** that transforms informal, ambiguous client project requests into evidence-backed requirements, side-by-side interpretations (**Interpretation Lab**), prioritized clarification questions (**Project Risk Radar**), and an editable brief & deliverables checklist—before work begins.

---

## Product Thesis

> *"A requirement is not fully understood just because it has been extracted. It is understood when the people involved agree on what it means."*

BriefReady keeps **source evidence**, **AI-generated interpretations**, and **human-confirmed decisions** strictly separated so AI suggestions are never silently promoted into client commitments.

---

## Implemented Features

1. **Request Input & Persistent Source Traceability:** Paste any client message or choose from 3 curated demo scenarios (`SaaS Landing Page & Client Portal`, `Artisan Bakery E-Commerce Store`, `Mobile Fitness Coaching MVP`). The original request stays visible in a side-by-side traceability panel with interactive quote highlighting.
2. **Evidence-Backed Extraction & Three-State Classification:** Extracts deliverables, features, constraints, timelines, responsibilities, and budget items and labels each as `Confirmed`, `Unclear`, or `Missing`.
   - `Confirmed` and `Unclear` items include verbatim `source_quote` spans verified against the original text.
   - `Missing` items are never given fabricated quotations (`source_quote = null`).
3. **Deterministic Quote Verification & Safeguards:** Any candidate quote that cannot be verified in the original text is stripped, and any `Confirmed` item lacking verified evidence is automatically downgraded to `Unclear`.
4. **Interpretation Lab (Signature Feature):** For ambiguous terms (e.g., *"modern, premium website"*, *"simple admin panel"*, *"ASAP"*), displays 2+ plausible interpretations with scope impact, effort/timeline implications, and explicit assumptions—all locked as unconfirmed possibilities until the user marks client confirmation.
5. **Project Risk Radar & Conflict Detection:** Flags conflicting statements (e.g., *"ASAP & lightweight"* vs. *"custom portal + admin panel"*) and ranks unresolved decisions (`0–100`) by impact and downstream dependencies with clear rationale.
6. **Prioritized Clarification Questions:** Ranks client-friendly, non-technical questions by Risk Radar score; supports inline editing, toggling, and one-click copying as a ready-to-send client email draft.
7. **Editable Brief & Deliverables Checklist:** Compiles confirmed scope and deliverables while keeping unresolved items clearly separated under **Open Decisions — To Be Confirmed** (`To be confirmed`). Supports editing metadata/notes, Markdown copy, `.md` download, and print export.
8. **Scope Guard:** Compares a follow-up client message against the baseline brief and classifies clauses as `Added`, `Modified`, `Conflict`, or `Existing` with verbatim quote verification.
9. **Zero-Key Demo Mode + Live AI Support:** Works immediately without any API key via the built-in Deterministic Demo Engine, and supports live **Gemini API** or **OpenAI API** orchestration when configured via backend environment variables.

---

## Future Scope (Not Yet Implemented)

- Versioned Scope Guard history with diff snapshots and explicit change-approval log
- Interactive dependency graph visualization (e.g., React Flow)
- Acceptance-criteria builder turning confirmed items into testable completion checks
- Reusable industry project templates and collaborative client/builder sign-off workspaces (Supabase persistence & user accounts)

---

## Technology Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons | Responsive workflow UI, Interpretation Lab, Editable Brief, Scope Guard |
| **Backend** | Python, FastAPI, Pydantic v2, httpx | Staged analysis pipeline, schema validation, deterministic verification |
| **AI Providers** | Gemini API (`gemini-2.5-flash`) or OpenAI API (`gpt-4o-mini`) + Built-in Demo Engine | Structured JSON extraction & interpretation generation (with zero-key demo fallback) |
| **Testing** | Pytest, FastAPI TestClient, Playwright | Backend unit/integration tests and end-to-end UI verification |
| **Deployment** | Vercel (Frontend) + Render (Backend) | Public web app with separated static frontend and Python API |

---

## Repository Structure

```text
briefready/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI routes & CORS configuration
│   │   ├── schemas.py         # Pydantic data models & guardrails
│   │   ├── ai_pipeline.py     # Staged Gemini/OpenAI pipeline + Demo fallback
│   │   ├── demo_engine.py     # Zero-API-key curated & heuristic demo analyzer
│   │   ├── validator.py       # Verbatim quote verification & Risk Radar scoring
│   │   ├── brief_builder.py   # Brief compiler & Scope Guard comparator
│   │   └── samples.py         # Curated sample client requests
│   ├── tests/
│   │   └── test_pipeline.py   # Automated backend test suite
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/        # SourcePanel, AnalysisView, InterpretationLabView, etc.
│   │   ├── api.ts             # Typed API client
│   │   ├── types.ts           # TypeScript interfaces
│   │   ├── App.tsx            # Workflow state & local persistence
│   │   └── index.css
│   ├── index.html
│   ├── package.json
│   ├── tailwind.config.js
│   ├── vite.config.ts
│   └── vercel.json            # Vercel build & SPA rewrite config
├── docs/
│   └── API.md                 # REST API endpoint documentation
├── .env.example               # Placeholder environment variables
├── .gitignore
├── render.yaml                # Render Blueprint for backend deployment
└── README.md
```

---

## Running Locally (Demo Mode — No API Key Required)

### Prerequisites
- Python 3.11+
- Node.js 20+ and npm

### 1. Start the Backend (FastAPI)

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

Verify the API is healthy at `http://127.0.0.1:8000/api/health` (or view Swagger docs at `http://127.0.0.1:8000/docs`).

> **Optional Live AI Mode:** Copy `.env.example` to `backend/.env` and set either `GEMINI_API_KEY` or `OPENAI_API_KEY`. Never commit `.env` to Git.

### 2. Start the Frontend (React + Vite)

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **`http://localhost:5173`** in your browser. Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

### 3. Run Automated Tests

```bash
cd backend
pytest -v
```

---

## Deploying Publicly (Render + Vercel)

### Step 1: Push to GitHub
Create a new GitHub repository and push this folder (ensure `.env` is **not** committed — `.gitignore` excludes it automatically):

```bash
git add .
git commit -m "Initial BriefReady submission build"
git branch -M main
git remote add origin https://github.com/<your-username>/briefready.git
git push -u origin main
```

### Step 2: Deploy Backend on Render
1. Sign in to [Render](https://render.com) and click **New → Web Service** (or **New → Blueprint** using `render.yaml`).
2. Connect your GitHub repository and configure:
   - **Root Directory:** `backend`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/health`
3. Add Environment Variables in Render:
   - `AI_PROVIDER` = `auto` (or `demo`)
   - `GEMINI_API_KEY` = *(optional — leave blank for Demo Mode)*
   - `ALLOWED_ORIGINS` = `https://<your-vercel-domain>.vercel.app,http://localhost:5173`
4. Deploy and copy your Render URL (e.g., `https://briefready-api.onrender.com`).

### Step 3: Deploy Frontend on Vercel
1. Sign in to [Vercel](https://vercel.com) and click **Add New → Project**.
2. Import your GitHub repository and set:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Vite
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
3. Add Environment Variable in Vercel:
   - `VITE_API_URL` = `https://<your-render-service>.onrender.com` (no trailing slash)
4. Deploy. Update `ALLOWED_ORIGINS` on Render with your exact Vercel URL if needed, then test the live site end-to-end.

---

## API Documentation

See [docs/API.md](docs/API.md) for full request/response schemas and endpoint descriptions.

---

## Team Cipher

| Member | Role | Contributions |
| :--- | :--- | :--- |
| **Mudrika Mishra** | AI & Backend Lead (`mudrika.mishra07@gmail.com`) | Staged AI analysis pipeline, FastAPI endpoints, Pydantic schemas, deterministic quote verification, and Responsible AI safeguards |
| **Kyana Srivastava** | Product & UX Lead | End-to-end user journey, evidence/suggestion/unresolved visual distinction, Interpretation Lab & brief editing flows |
| **Samriddhi Sarva** | Frontend & Integration Lead | React + Vite + Tailwind CSS interface, reusable cards, API integration, local persistence, and Vercel/Render deployment readiness |
| **Pragati Sharma** | Research, QA & Documentation Lead | Sample client scenarios, edge-case & quotation verification testing, API/setup documentation, and hackathon submission report |
