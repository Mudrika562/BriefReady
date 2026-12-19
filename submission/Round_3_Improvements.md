# BriefReady — Round 3 Improvements (From Round 2 to Final Release)

**Team:** Team Cipher  
**Product:** BriefReady  

This document summarizes every improvement implemented in Round 3 on top of the Round 2 baseline, focused on fulfilling our three Round 2 commitments, hardening reliability, and polishing usability.

---

## 1. Commitment 1 — Interpretation Detection (Upgraded)

- **Multi-Trigger Sentence Extraction (`demo_engine.py`):** Replaced single-match-per-sentence stopping (`break`) with multi-trigger scanning and deduplication so a dense sentence like *"modern, premium website with a simple admin panel ASAP"* surfaces all distinct ambiguities rather than stopping after the first match.
- **Expanded Ambiguity Vocabulary:** Added detection for UX/quality qualifiers (`clean`, `user-friendly`, `intuitive`, `high quality`), automation/scale terms (`robust`, `flexible`, `cms`), and open-ended integrations (`integrate`, `third-party`, `etc.`, `similar to`).
- **Deliverable Comparison & Impact Deltas (`schemas.py`, `validator.py`, `InterpretationLabView.tsx`):** Added `deliverable_difference` summaries and per-option `deliverable_delta` explanations showing exactly how choosing Option A vs. Option B changes the expected deliverable.
- **Inline Ambiguous Phrase Highlighting & Reversible Actions:** Highlighted the exact ambiguous token inside the source quote and added a **Reset** action so users can revert accidental confirmations back to `unconfirmed` or `awaiting_confirmation`.

---

## 2. Commitment 2 — Risk Identification (Upgraded)

- **Explainable 4-Criterion Risk Scoring (`validator.py`):** Replaced opaque single-number scores with structured `RiskScoreFactor` breakdowns:
  1. Uncertainty / Gap Type (`Missing` = +38, `Unclear` = +34, `Conflicted` = +20)
  2. Scope / Delivery Impact (`High` = +32, `Medium` = +18, `Low` = +8)
  3. Downstream Dependencies (+8 per blocked item, max +16)
  4. Active Conflict Exposure (+14 if tied to a contradiction)
- **Explicit Consequences & Evidence Links:** Added `consequence` explanations ("what goes wrong if left unresolved"), classification tags (`Missing` vs. `Unclear`), and clickable evidence quotes (or explicit `"Missing from original request"` notices).
- **Live Resolution Sync (`AnalysisView.tsx`):** Risk Radar cards now react dynamically as the user resolves requirements or confirms interpretations, showing open risk count vs. resolved badges.

---

## 3. Commitment 3 — Scope Protection (Upgraded)

- **Dual-Evidence Comparison (`brief_builder.py`, `ScopeGuardView.tsx`):** Every Scope Guard finding now pairs verified follow-up request quotes (`source_quote`, `quote_verified`) alongside `baseline_evidence` and `baseline_status` (`Confirmed`, `To be confirmed`, or `Not in baseline`) from the agreed brief.
- **Improved Clause & Contradiction Detection:** Enhanced clause splitting, deduplication, and detection for timeline shifts, removals/contradictions (`forget`, `drop`, `instead of`), scope modifications, new additions, and existing covered items.
- **Manual Review Controls & No Auto-Approval (`auto_approved: false`):** Added explicit review decision buttons (`Pending Review`, `Keep Separate (Phase 2)`, `Accept Manually`, `Push Back`) and a one-click **Copy Client Impact Reply** generator.

---

## 4. Reliability, Error Handling & Hostile-Judge Hardening

- **Graceful Live AI Fallback (`ai_pipeline.py`):** If a configured Gemini or OpenAI call times out, returns an HTTP error, or emits malformed/invalid JSON, BriefReady automatically falls back to the Deterministic Engine instead of crashing with HTTP 502—and discloses `fallback_triggered` + `fallback_reason` transparently in the UI.
- **Strict Input Validation (`schemas.py`, `App.tsx`):** Added Pydantic validators rejecting whitespace-only strings (`"        "`) and oversized requests cleanly with clear inline messages.
- **Low-Signal & Repeated-Text Handling (`demo_engine.py`):** Deduplicates repeated sentences and detects gibberish / zero-requirement inputs (`low_signal_warning`) without inventing fake deliverables.
- **Resilient API Client, Cold-Start Handling & Clipboard (`api.ts`, `App.tsx`, `clipboard.ts`):** Uses `65s`/`75s` `AbortController` timeouts (accommodating 20–50s Render free-tier cold starts), automatic one-time retry on idempotent GET bootstrap calls, progressive cold-start loading feedback, synchronous `useRef` submission locks preventing duplicate POST requests, safe manual retry buttons, and non-HTTPS clipboard fallback + `.txt` download for clarification questions.

---

## 5. Product Design & Workflow Completeness

- **Browser Back/Forward & Refresh Persistence:** Synced the 6-step workflow with URL hashes (`#input` through `#scope-guard`) and `localStorage` so refreshing or using browser Back/Forward buttons preserves context.
- **First-Time User Onboarding Strip:** Added a 3-card overview strip on the Request Input view explaining what BriefReady does, what users enter, and what they receive.
- **CORS Readiness (`main.py`):** Added `ALLOWED_ORIGIN_REGEX` support alongside `ALLOWED_ORIGINS` for seamless Vercel-to-Render connectivity.
