from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any, Literal, Optional

import httpx
from pydantic import BaseModel, Field

from app.brief_builder import compare_scope_deterministic
from app.demo_engine import RESPONSIBLE_AI_NOTICE, analyze_in_demo_mode
from app.schemas import (
    AnalyzeResponse,
    ConflictItem,
    InterpretationLabItem,
    RequirementItem,
    ScopeChangeItem,
    ScopeCompareRequest,
    ScopeCompareResponse,
)
from app.validator import validate_and_harden_analysis, verify_source_quote


class _Stage1Payload(BaseModel):
    project_title_suggestion: str = "Client Project Brief"
    requirements: list[RequirementItem] = Field(default_factory=list)
    conflicts: list[ConflictItem] = Field(default_factory=list)


class _Stage2Payload(BaseModel):
    interpretation_lab: list[InterpretationLabItem] = Field(default_factory=list)


class _ScopeCompareLLMPayload(BaseModel):
    changes: list[ScopeChangeItem] = Field(default_factory=list)


def resolve_active_provider(use_demo: bool = False) -> tuple[Literal["demo", "gemini", "openai"], str]:
    if use_demo:
        return "demo", "BriefReady Deterministic Demo Engine"

    pref = os.getenv("AI_PROVIDER", "auto").strip().lower()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()

    if pref == "demo":
        return "demo", "BriefReady Deterministic Demo Engine"
    if pref == "gemini" and gemini_key:
        return "gemini", os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    if pref == "openai" and openai_key:
        return "openai", os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    # Auto selection
    if gemini_key:
        return "gemini", os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    if openai_key:
        return "openai", os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    return "demo", "BriefReady Deterministic Demo Engine"


def _parse_llm_json(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    fence_match = re.match(r"^```(?:json)?\s*\n?(.*?)\n?```$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("LLM response JSON root must be an object.")
    return parsed


def _format_fallback_reason(provider: str, exc: Exception) -> str:
    label = provider.upper()
    if isinstance(exc, httpx.TimeoutException):
        return f"Live {label} request timed out; BriefReady automatically switched to the Deterministic Fallback Engine."
    if isinstance(exc, httpx.HTTPStatusError):
        return (
            f"Live {label} provider returned HTTP {exc.response.status_code}; "
            "BriefReady automatically switched to the Deterministic Fallback Engine."
        )
    if isinstance(exc, (json.JSONDecodeError, ValueError)):
        return (
            f"Live {label} returned malformed or invalid structured output; "
            "BriefReady automatically switched to the Deterministic Fallback Engine."
        )
    return (
        f"Live {label} provider unavailable ({type(exc).__name__}); "
        "BriefReady automatically switched to the Deterministic Fallback Engine."
    )


async def run_analysis_pipeline(
    request_text: str, use_demo: bool = False, sample_id: Optional[str] = None
) -> AnalyzeResponse:
    provider, model_name = resolve_active_provider(use_demo=use_demo)
    if provider == "demo":
        return analyze_in_demo_mode(request_text=request_text, sample_id=sample_id)

    try:
        # Stage 1: Requirement & span extraction + Three-state classification + Conflicts
        stage1_raw = await _call_llm_json(
            provider=provider,
            model=model_name,
            system_prompt=(
                "You are BriefReady's Stage 1 Extraction & Classification Engine. "
                "Extract deliverables, features, constraints, timelines, responsibilities, and budget items from the client request. "
                "Classify each item strictly as 'Confirmed', 'Unclear', or 'Missing'. "
                "Rules: "
                "1) Confirmed and Unclear items MUST include an exact verbatim 'source_quote' copied from the request text. "
                "2) Missing items MUST have source_quote=null (never invent quotations). "
                "3) Never treat vague terms ('modern', 'premium', 'simple', 'ASAP', 'smart') as Confirmed; mark them 'Unclear'. "
                "4) Identify any conflicting statements in 'conflicts'. "
                "5) Set resolution_status='unconfirmed' for all Unclear and Missing items. "
                "Return valid JSON matching the requested schema."
            ),
            user_prompt=(
                "Analyze the client request below and return JSON with keys: "
                "project_title_suggestion (string), "
                "requirements (list of {id, title, description, category [deliverable|feature|constraint|timeline|responsibility|budget|other], "
                "classification [Confirmed|Unclear|Missing], resolution_status [confirmed_by_client|unconfirmed], "
                "source_quote (verbatim string or null), ambiguity_reason (string or null), conflict_with (string or null), "
                "depends_on (list of req ids), impact_level [High|Medium|Low]}), "
                "conflicts (list of {id, title, description, item_ids, quotes, severity [Critical|High|Medium|Low]}).\n\n"
                f"CLIENT REQUEST:\n{request_text}"
            ),
        )
        stage1 = _Stage1Payload.model_validate(stage1_raw)
        if not stage1.requirements:
            raise ValueError("Stage 1 returned zero requirements.")

        unclear_items = [r for r in stage1.requirements if r.classification == "Unclear"]

        # Stage 2: Generate Interpretation Lab alternatives ONLY for Unclear items
        lab_items: list[InterpretationLabItem] = []
        if unclear_items:
            unclear_summary = [
                {
                    "requirement_id": r.id,
                    "title": r.title,
                    "source_quote": r.source_quote,
                    "ambiguity_reason": r.ambiguity_reason,
                }
                for r in unclear_items
            ]
            stage2_raw = await _call_llm_json(
                provider=provider,
                model=model_name,
                system_prompt=(
                    "You are BriefReady's Stage 2 Interpretation Lab Engine. "
                    "For each Unclear requirement, produce 2-3 plausible interpretations that a client might mean. "
                    "Rules: "
                    "1) Always present options as possibilities requiring client confirmation (is_confirmed must be false). "
                    "2) Explain how choosing each option changes the expected deliverable (deliverable_delta & deliverable_difference). "
                    "3) Never invent prices, guaranteed dates, or claim an option is approved. "
                    "4) Write one concise, non-technical clarification_question the builder can send to the client. "
                    "Return valid JSON."
                ),
                user_prompt=(
                    "Return JSON with key 'interpretation_lab' containing items with keys: "
                    "{requirement_id, ambiguous_phrase, source_quote, why_it_matters, deliverable_difference, clarification_question, "
                    "options: [{id, label, meaning, scope_impact, deliverable_delta, timeline_effort, assumptions: [string], is_confirmed: false}]}.\n\n"
                    f"ORIGINAL REQUEST:\n{request_text}\n\n"
                    f"UNCLEAR ITEMS:\n{json.dumps(unclear_summary, ensure_ascii=False)}"
                ),
            )
            stage2 = _Stage2Payload.model_validate(stage2_raw)
            lab_items = stage2.interpretation_lab

        stages = [
            f"Stage 1: Structured extraction & three-state classification ({provider}:{model_name})",
            f"Stage 2: Interpretation Lab generation for unclear items ({provider}:{model_name})",
            "Stage 3: Deterministic quote verification, Pydantic validation & Risk Radar ranking",
        ]

        hardened_reqs, hardened_lab, risks, questions, stats, validation = (
            validate_and_harden_analysis(
                original_text=request_text,
                requirements=stage1.requirements,
                conflicts=stage1.conflicts,
                interpretation_lab=lab_items,
                stages_executed=stages,
            )
        )

        return AnalyzeResponse(
            analysis_id=f"{provider}-{uuid.uuid4().hex[:8]}",
            mode=provider,
            model_used=model_name,
            fallback_triggered=False,
            fallback_reason=None,
            original_text=request_text,
            project_title_suggestion=stage1.project_title_suggestion,
            summary_stats=stats,
            requirements=hardened_reqs,
            conflicts=stage1.conflicts,
            interpretation_lab=hardened_lab,
            risk_radar=risks,
            clarification_questions=questions,
            validation_report=validation,
            responsible_ai_notice=RESPONSIBLE_AI_NOTICE,
        )
    except Exception as exc:
        reason = _format_fallback_reason(provider, exc)
        fallback_res = analyze_in_demo_mode(request_text=request_text, sample_id=sample_id)
        fallback_res.fallback_triggered = True
        fallback_res.fallback_reason = reason
        fallback_res.model_used = "BriefReady Deterministic Fallback Engine (Live AI Unavailable)"
        fallback_res.validation_report.stages_executed.insert(
            0, f"Fallback Notice: {reason}"
        )
        return fallback_res


async def run_scope_comparison(payload: ScopeCompareRequest) -> ScopeCompareResponse:
    provider, model_name = resolve_active_provider(use_demo=payload.use_demo)
    if provider == "demo":
        return compare_scope_deterministic(payload)

    try:
        baseline_summary = [
            {
                "id": r.id,
                "title": r.title,
                "classification": r.classification,
                "status": r.resolution_status,
                "source_quote": r.source_quote,
            }
            for r in payload.baseline_requirements
        ]
        raw = await _call_llm_json(
            provider=provider,
            model=model_name,
            system_prompt=(
                "You are BriefReady's Scope Guard Engine. Compare a follow-up client message against the baseline requirements. "
                "Classify each clause in the follow-up message as Added, Modified, Conflict, or Existing. "
                "Include an exact verbatim source_quote from the follow-up message and matching baseline_evidence from the baseline. "
                "Set auto_approved=false on all items."
            ),
            user_prompt=(
                "Return JSON with key 'changes': [{id, title, status [Added|Modified|Conflict|Existing], "
                "source_quote, related_baseline_title, baseline_evidence, baseline_status [Confirmed|To be confirmed|Not in baseline], "
                "explanation, impact_summary, recommended_action, auto_approved: false}].\n\n"
                f"BASELINE:\n{json.dumps(baseline_summary, ensure_ascii=False)}\n\n"
                f"AGREED BRIEF SUMMARY:\n{json.dumps(payload.agreed_brief_summary, ensure_ascii=False)}\n\n"
                f"FOLLOW-UP MESSAGE:\n{payload.follow_up_message}"
            ),
        )
        parsed = _ScopeCompareLLMPayload.model_validate(raw)
        verified_changes: list[ScopeChangeItem] = []
        for item in parsed.changes:
            verified, recovered = verify_source_quote(payload.follow_up_message, item.source_quote)
            item.source_quote = recovered
            item.quote_verified = verified
            item.auto_approved = False
            verified_changes.append(item)

        summary = {
            "Added": sum(1 for c in verified_changes if c.status == "Added"),
            "Modified": sum(1 for c in verified_changes if c.status == "Modified"),
            "Conflict": sum(1 for c in verified_changes if c.status == "Conflict"),
            "Existing": sum(1 for c in verified_changes if c.status == "Existing"),
        }
        return ScopeCompareResponse(
            mode=provider,
            fallback_triggered=False,
            fallback_reason=None,
            follow_up_message=payload.follow_up_message,
            changes=verified_changes,
            summary=summary,
        )
    except Exception as exc:
        reason = _format_fallback_reason(provider, exc)
        return compare_scope_deterministic(payload, fallback_reason=reason)


async def _call_llm_json(
    provider: Literal["gemini", "openai"],
    model: str,
    system_prompt: str,
    user_prompt: str,
) -> dict[str, Any]:
    if provider == "gemini":
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, params={"key": api_key}, json=body)
            resp.raise_for_status()
            data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return _parse_llm_json(text)

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    body = {
        "model": model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(url, headers=headers, json=body)
        resp.raise_for_status()
        data = resp.json()
    text = data["choices"][0]["message"]["content"]
    return _parse_llm_json(text)
