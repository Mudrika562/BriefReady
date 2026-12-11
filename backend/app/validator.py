from __future__ import annotations

import re
from typing import Tuple

from app.schemas import (
    ClarificationQuestion,
    ConflictItem,
    InterpretationLabItem,
    RequirementItem,
    RiskRadarItem,
    SeverityLevel,
    SummaryStats,
    ValidationReport,
)


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def verify_source_quote(original_text: str, quote: str | None) -> Tuple[bool, str | None]:
    """
    Deterministically verify that `quote` exists in `original_text`.
    Checks exact match first, then case-insensitive / whitespace-normalized match.
    Returns (is_verified, cleaned_quote_from_original_or_none).
    """
    if not quote or not quote.strip():
        return False, None

    cleaned = quote.strip().strip('"\'“”')
    if not cleaned:
        return False, None

    if cleaned in original_text:
        return True, cleaned

    # Case-insensitive exact span recovery from original_text
    idx = original_text.lower().find(cleaned.lower())
    if idx != -1:
        return True, original_text[idx : idx + len(cleaned)]

    # Whitespace-normalized comparison
    norm_orig = _normalize_whitespace(original_text)
    norm_quote = _normalize_whitespace(cleaned)
    if norm_quote.lower() in norm_orig.lower():
        return True, cleaned

    return False, None


def validate_and_harden_analysis(
    original_text: str,
    requirements: list[RequirementItem],
    conflicts: list[ConflictItem],
    interpretation_lab: list[InterpretationLabItem],
    stages_executed: list[str],
) -> tuple[
    list[RequirementItem],
    list[InterpretationLabItem],
    list[RiskRadarItem],
    list[ClarificationQuestion],
    SummaryStats,
    ValidationReport,
]:
    """
    Enforce deterministic validation and Responsible AI safeguards:
    1. Missing items MUST NOT carry fabricated source_quote values.
    2. Confirmed / Unclear items with unverified quotes have their quote stripped;
       Confirmed items without a verified quote are downgraded to Unclear.
    3. Unclear / Missing items are never initialized as confirmed_by_client.
    4. Interpretation Lab options always retain is_confirmed=False.
    5. Risk Radar and Clarification Questions are deterministically scored & ranked.
    """
    quotes_checked = 0
    quotes_verified = 0
    quotes_downgraded = 0
    missing_quotes_stripped = 0

    hardened_reqs: list[RequirementItem] = []

    for req in requirements:
        item = req.model_copy(deep=True)

        # Safeguard 1: Missing items must never have fabricated quotations
        if item.classification == "Missing":
            if item.source_quote:
                missing_quotes_stripped += 1
            item.source_quote = None
            item.quote_verified = False
            if item.resolution_status == "confirmed_by_client":
                item.resolution_status = "unconfirmed"
            hardened_reqs.append(item)
            continue

        # Safeguard 2: Verify quotation against original text
        if item.source_quote:
            quotes_checked += 1
            verified, recovered_quote = verify_source_quote(original_text, item.source_quote)
            if verified and recovered_quote:
                item.source_quote = recovered_quote
                item.quote_verified = True
                quotes_verified += 1
            else:
                item.source_quote = None
                item.quote_verified = False
                quotes_downgraded += 1
                item.verification_note = (
                    "Quoted phrase could not be verified verbatim in the source request; "
                    "downgraded from evidence-backed status for human review."
                )
                if item.classification == "Confirmed":
                    item.classification = "Unclear"
                    item.ambiguity_reason = (
                        item.ambiguity_reason
                        or "Source quotation could not be verified verbatim against the request."
                    )
        else:
            item.quote_verified = False
            if item.classification == "Confirmed":
                quotes_downgraded += 1
                item.classification = "Unclear"
                item.verification_note = (
                    "No verifiable source quote provided; moved to Unclear for confirmation."
                )
                item.ambiguity_reason = (
                    item.ambiguity_reason
                    or "No verbatim source evidence was found for this item."
                )

        # Safeguard 3: Never auto-confirm Unclear items
        if item.classification == "Unclear" and item.resolution_status == "confirmed_by_client":
            item.resolution_status = "unconfirmed"
        elif item.classification == "Confirmed" and item.quote_verified:
            # Confirmed items with verified evidence start ready as confirmed_by_client unless edited
            if item.resolution_status == "unconfirmed":
                item.resolution_status = "confirmed_by_client"

        hardened_reqs.append(item)

    req_by_id = {r.id: r for r in hardened_reqs}

    # Harden Interpretation Lab items
    hardened_lab: list[InterpretationLabItem] = []
    for lab in interpretation_lab:
        lab_copy = lab.model_copy(deep=True)
        verified, recovered = verify_source_quote(original_text, lab_copy.source_quote)
        if verified and recovered:
            lab_copy.source_quote = recovered
            lab_copy.quote_verified = True
        else:
            parent = req_by_id.get(lab_copy.requirement_id)
            if parent and parent.source_quote and parent.quote_verified:
                lab_copy.source_quote = parent.source_quote
                lab_copy.quote_verified = True
            else:
                lab_copy.source_quote = None
                lab_copy.quote_verified = False

        # Ensure every AI option stays explicitly unconfirmed
        for opt in lab_copy.options:
            opt.is_confirmed = False
        hardened_lab.append(lab_copy)

    # Deterministic Risk Radar scoring for Unclear & Missing items
    risk_items, questions = _build_risk_radar_and_questions(
        hardened_reqs, conflicts, hardened_lab
    )

    confirmed_count = sum(1 for r in hardened_reqs if r.classification == "Confirmed")
    unclear_count = sum(1 for r in hardened_reqs if r.classification == "Unclear")
    missing_count = sum(1 for r in hardened_reqs if r.classification == "Missing")
    evidence_candidates = confirmed_count + unclear_count
    verified_rate = (
        round((quotes_verified / quotes_checked) * 100.0, 1)
        if quotes_checked > 0
        else (100.0 if evidence_candidates == 0 else 0.0)
    )

    stats = SummaryStats(
        total_items=len(hardened_reqs),
        confirmed_count=confirmed_count,
        unclear_count=unclear_count,
        missing_count=missing_count,
        conflict_count=len(conflicts),
        verified_quote_rate=verified_rate,
    )

    report = ValidationReport(
        stages_executed=stages_executed,
        quotes_checked=quotes_checked,
        quotes_verified=quotes_verified,
        quotes_downgraded=quotes_downgraded,
        missing_quotes_stripped=missing_quotes_stripped,
        safeguards_applied=[
            "Verbatim source-quote verification against original pasted text",
            "Automatic downgrade of any Confirmed item lacking a verified quote",
            "Zero-quote enforcement on Missing items (no fabricated evidence)",
            "AI-generated interpretations locked to unconfirmed possibility status",
            "Deterministic Risk Radar impact & dependency prioritization",
        ],
    )

    return hardened_reqs, hardened_lab, risk_items, questions, stats, report


def _impact_area_for_category(category: str) -> str:
    mapping = {
        "deliverable": "Scope & Deliverables",
        "feature": "Architecture & Scope",
        "constraint": "Technical Constraints",
        "timeline": "Timeline & Delivery",
        "responsibility": "Content & Ownership",
        "budget": "Budget & Commercials",
        "other": "Project Alignment",
    }
    return mapping.get(category, "Project Alignment")


def _severity_from_score(score: int) -> SeverityLevel:
    if score >= 82:
        return "Critical"
    if score >= 65:
        return "High"
    if score >= 45:
        return "Medium"
    return "Low"


def _build_risk_radar_and_questions(
    requirements: list[RequirementItem],
    conflicts: list[ConflictItem],
    lab_items: list[InterpretationLabItem],
) -> tuple[list[RiskRadarItem], list[ClarificationQuestion]]:
    # Build reverse dependency map: how many items depend on each requirement ID
    dependents: dict[str, list[str]] = {r.id: [] for r in requirements}
    for r in requirements:
        for dep_id in r.depends_on:
            if dep_id in dependents:
                dependents[dep_id].append(r.title)

    conflict_req_ids: set[str] = set()
    for c in conflicts:
        conflict_req_ids.update(c.item_ids)

    lab_by_req: dict[str, InterpretationLabItem] = {
        lab.requirement_id: lab for lab in lab_items
    }

    risks: list[RiskRadarItem] = []
    for r in requirements:
        if r.classification == "Confirmed" and r.id not in conflict_req_ids:
            continue

        base = 40
        if r.classification == "Missing":
            base += 18
        elif r.classification == "Unclear":
            base += 14

        if r.impact_level == "High":
            base += 20
        elif r.impact_level == "Medium":
            base += 10

        blocked = dependents.get(r.id, [])
        dep_bonus = min(len(blocked) * 8, 20)
        conflict_bonus = 14 if (r.id in conflict_req_ids or r.conflict_with) else 0
        score = min(99, max(25, base + dep_bonus + conflict_bonus))
        severity = _severity_from_score(score)

        reasons: list[str] = []
        if r.classification == "Missing":
            reasons.append("Unaddressed in the initial request")
        else:
            reasons.append("Ambiguous wording leaves multiple scope paths")
        if r.impact_level == "High":
            reasons.append("high impact on architecture, cost, or delivery")
        if blocked:
            reasons.append(f"blocks or shapes {len(blocked)} downstream item(s)")
        if r.id in conflict_req_ids or r.conflict_with:
            reasons.append("involved in a potential scope/timeline conflict")

        rationale = (
            f"Prioritized as {severity} ({score}/100): " + "; ".join(reasons) + "."
        )

        risks.append(
            RiskRadarItem(
                id=f"risk-{r.id}",
                requirement_id=r.id,
                title=r.title,
                risk_score=score,
                severity=severity,
                impact_area=_impact_area_for_category(r.category),
                dependency_count=len(blocked),
                blocked_items=blocked,
                rationale=rationale,
            )
        )

    risks.sort(key=lambda x: (-x.risk_score, -x.dependency_count, x.title))

    questions: list[ClarificationQuestion] = []
    for idx, risk in enumerate(risks, start=1):
        req = next((r for r in requirements if r.id == risk.requirement_id), None)
        if not req:
            continue
        lab = lab_by_req.get(req.id)
        if lab and lab.clarification_question:
            q_text = lab.clarification_question
        else:
            q_text = _default_question_for_req(req)

        why_text = (
            req.ambiguity_reason
            or (
                f"Clarifies {risk.impact_area.lower()} before committing to a timeline or build plan."
            )
        )
        questions.append(
            ClarificationQuestion(
                id=f"q-{req.id}",
                requirement_id=req.id,
                priority_rank=idx,
                risk_score=risk.risk_score,
                severity=risk.severity,
                question=q_text,
                why_asking=why_text,
                related_phrase=req.source_quote,
                included_in_export=True,
            )
        )

    return risks, questions


def _default_question_for_req(req: RequirementItem) -> str:
    if req.category == "budget":
        return "Do you have a target budget range or preferred phase-1 ceiling so we can recommend the right level of scope?"
    if req.category == "timeline":
        return "Is there a fixed launch date or milestone we need to hit, and which features are must-haves vs. phase-2?"
    if req.category == "responsibility":
        return "Who will provide the final copy, branding assets, and content before launch, and when do you expect them to be ready?"
    if req.category == "constraint":
        return f"Could you clarify the specific technical or hosting requirements for '{req.title}'?"
    return f"For '{req.title}', what does success look like for version 1 so we align on exact deliverables?"
