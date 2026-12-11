# BriefReady REST API Documentation

Base URL (Local): `http://127.0.0.1:8000`  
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
Returns curated realistic client project requests (and sample follow-up messages for Scope Guard) so judges and users can test BriefReady immediately without writing a prompt.

**Response (`200 OK`):** Array of `SampleRequestItem` objects (`id`, `title`, `tag`, `summary`, `request_text`, `follow_up_example`).

---

## 3. Analyze Client Request

### `POST /api/analyze`
Executes BriefReady's staged analysis pipeline:
1. Requirement & span extraction
2. Three-state classification (`Confirmed`, `Unclear`, `Missing`) & conflict detection
3. Interpretation Lab alternative generation for `Unclear` items
4. Deterministic verbatim quote verification, Pydantic validation, and Project Risk Radar ranking

**Request Body:**
```json
{
  "request_text": "Hi team, we need a modern, premium website...",
  "use_demo": true,
  "sample_id": "saas-portal"
}
```
- `request_text` (string, 15–15,000 chars): Raw pasted client message.
- `use_demo` (boolean, default `false`): Forces deterministic zero-key Demo Mode.
- `sample_id` (optional string): Associates curated demo scenario if unmodified.

**Response (`200 OK`):** `AnalyzeResponse` containing:
- `mode` (`"demo" | "gemini" | "openai"`) & `model_used`
- `summary_stats` (`confirmed_count`, `unclear_count`, `missing_count`, `conflict_count`, `verified_quote_rate`)
- `requirements[]` (with `source_quote`, `quote_verified`, `resolution_status`, `ambiguity_reason`, `impact_level`)
- `conflicts[]`
- `interpretation_lab[]` (with `options[]` locked to `is_confirmed: false`)
- `risk_radar[]` (deterministically scored `1–100` with severity & rationale)
- `clarification_questions[]` (ranked by Risk Radar score)
- `validation_report` (quotes checked, verified, downgraded, missing quotes stripped, safeguards applied)

---

## 4. Generate Editable Brief & Checklist

### `POST /api/brief/generate`
Compiles a structured project brief and deliverables checklist strictly from human-confirmed resolutions. Unresolved or awaiting-confirmation items remain clearly isolated under `to_be_confirmed` and marked `"To be confirmed"`.

**Request Body:** `BriefGenerateRequest` (`project_title`, `client_name`, `prepared_by`, `original_text`, `requirements`, `interpretation_lab`, `custom_notes`).

**Response (`200 OK`):** `BriefResponse` (`confirmed_summary`, `confirmed_deliverables`, `constraints_and_timeline`, `responsibilities`, `to_be_confirmed`, `not_applicable_items`, `markdown_export`).

---

## 5. Scope Guard Comparison

### `POST /api/scope-guard/compare`
Compares a follow-up client message against the current baseline requirements and classifies each statement as `Added`, `Modified`, `Conflict`, or `Existing` with verbatim quote verification.

**Request Body:** `ScopeCompareRequest` (`baseline_requirements`, `follow_up_message`, `use_demo`).

**Response (`200 OK`):** `ScopeCompareResponse` (`mode`, `follow_up_message`, `changes[]`, `summary`).
