from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.ai_pipeline import resolve_active_provider, run_analysis_pipeline, run_scope_comparison
from app.brief_builder import generate_brief
from app.samples import SAMPLES
from app.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    BriefGenerateRequest,
    BriefResponse,
    SampleRequestItem,
    ScopeCompareRequest,
    ScopeCompareResponse,
)

# Load .env if present locally (never required in Demo Mode)
_ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
_BACKEND_ENV = Path(__file__).resolve().parents[1] / ".env"
if _BACKEND_ENV.exists():
    load_dotenv(_BACKEND_ENV)
elif _ROOT_ENV.exists():
    load_dotenv(_ROOT_ENV)


app = FastAPI(
    title="BriefReady API",
    description=(
        "Expectation Alignment Engine API by Team Cipher. "
        "Turns unstructured client requests into evidence-backed briefs, "
        "Interpretation Lab comparisons, Risk Radar priorities, and Scope Guard checks."
    ),
    version="1.0.0",
)

_raw_origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173",
)
allowed_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]
for _local_origin in ("http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:4173", "http://127.0.0.1:4173"):
    if _local_origin not in allowed_origins:
        allowed_origins.append(_local_origin)

allowed_origin_regex = os.getenv(
    "ALLOWED_ORIGIN_REGEX",
    r"^https://[a-zA-Z0-9-]+\.vercel\.app$",
).strip() or None

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=allowed_origin_regex,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict[str, object]:
    provider, model_name = resolve_active_provider(use_demo=False)
    return {
        "status": "ok",
        "service": "BriefReady API",
        "version": "1.0.0",
        "active_provider": provider,
        "model": model_name,
        "demo_mode_available": True,
        "live_ai_configured": provider in ("gemini", "openai"),
    }


@app.get("/api/samples", response_model=list[SampleRequestItem])
def list_samples() -> list[SampleRequestItem]:
    return SAMPLES


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze_request(payload: AnalyzeRequest) -> AnalyzeResponse:
    try:
        return await run_analysis_pipeline(
            request_text=payload.request_text,
            use_demo=payload.use_demo,
            sample_id=payload.sample_id,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=(
                f"Analysis pipeline error ({type(exc).__name__}). "
                "You can toggle Demo Mode to test BriefReady without an external AI key."
            ),
        ) from exc


@app.post("/api/brief/generate", response_model=BriefResponse)
def build_brief(payload: BriefGenerateRequest) -> BriefResponse:
    return generate_brief(payload)


@app.post("/api/scope-guard/compare", response_model=ScopeCompareResponse)
async def scope_guard_compare(payload: ScopeCompareRequest) -> ScopeCompareResponse:
    try:
        return await run_scope_comparison(payload)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Scope Guard comparison error ({type(exc).__name__}).",
        ) from exc
