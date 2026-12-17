# BriefReady REST API Documentation

Base URL (Local): `http://127.0.0.1:8000`  
Hosted Render API: `https://briefready-api-sqyy.onrender.com`  
Interactive OpenAPI / Swagger Docs: `GET /docs`  
OpenAPI JSON Schema: `GET /openapi.json`

---

## 1. Health & Mode Check

### `GET /api/health`
Returns service status, active AI provider (`demo`, `gemini`, or `openai`), and whether Live AI credentials are configured.

**Response (`200 OK`):**
```json
{
  "status": "ok",
  "service": "BriefReady API",
  "version": "1.0.0",
  "active_provider": "demo",
  "model": "BriefReady Deterministic Demo Engine",
  "demo_mode_available": true,
  "live_ai_configured": false
}
```

---

## 2. Sample Client Requests

### `GET /api/samples`
Returns three curated client project requests and matching follow-up Scope Guard examples (`saas-portal`, `bakery-ecommerce`, `fitness-mvp`).

---

## 3. Analyze Client Request

### `POST /api/analyze`
Executes BriefReady's staged analysis pipeline:
1. Request validation (`15–15,000` non-whitespace characters)
2. Requirement & span extraction + Three-state classification (`Confirmed`, `Unclear`, `Missing`) + Conflict detection
3. Interpretation Lab generation for `Unclear` items (with `deliverable_difference` and `deliverable_delta`)
4. Deterministic verbatim quote verification, Pydantic validation, and explainable 4-criterion Risk Radar scoring

If Live AI is enabled and fails (timeout, HTTP error, or malformed JSON), BriefReady automatically falls back to the Deterministic Fallback Engine and returns `fallback_triggered: true` with `fallback_reason`.

**Request Body:**
```json
{
  "request_text": "Hi team, we need a modern, premium website...",
  "use_demo": true,
  "sample_id": "saas-portal"
}
```

**Response (`200 OK`):** `AnalyzeResponse` containing `mode`, `model_used`, `fallback_triggered`, `fallback_reason`, `low_signal_warning`, `summary_stats`, `requirements[]`, `conflicts[]`, `interpretation_lab[]`, `risk_radar[]` (with `consequence` and `score_factors[]`), `clarification_questions[]`, `validation_report`, and `responsible_ai_notice`.

---

## 4. Generate Editable Brief & Checklist

### `POST /api/brief/generate`
Compiles a structured project brief and deliverables checklist strictly from items with `resolution_status == "confirmed_by_client"`. Unresolved and `awaiting_confirmation` items remain clearly separated under `to_be_confirmed` and marked `"To be confirmed"`.

---

## 5. Scope Guard Comparison

### `POST /api/scope-guard/compare`
Compares a follow-up client message (`10–10,000` non-whitespace characters) against the baseline requirements and agreed brief summary. Classifies each clause as `Added`, `Modified`, `Conflict`, or `Existing`, attaches both follow-up `source_quote` (`quote_verified`) and `baseline_evidence` (`baseline_status`), and enforces `auto_approved: false`.
