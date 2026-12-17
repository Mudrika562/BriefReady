from __future__ import annotations

import re
from typing import Tuple

from app.schemas import (
    ClarificationQuestion,
    ConflictItem,
    InterpretationLabItem,
    RequirementItem,
    RiskRadarItem,
    RiskScoreFactor,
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
    if norm_quote and norm_quote.lower() in norm_orig.lower():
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
    5. Risk Radar and Clarification Questions are deterministically scored & ranked
       with explicit, explainable score factors and consequences.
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

        if not lab_copy.deliverable_difference and len(lab_copy.options) >= 2:
            lab_copy.deliverable_difference = (
                f"Choosing '{lab_copy.options[0].label}' yields {lab_copy.options[0].scope_impact.rstrip('.')} "
                f"versus '{lab_copy.options[1].label}', which {lab_copy.options[1].scope_impact.lower().rstrip('.')}."
            )

        # Ensure every AI option stays explicitly unconfirmed
        for opt in lab_copy.options:
            opt.is_confirmed = False
            if not opt.deliverable_delta:
                opt.deliverable_delta = opt.scope_impact
        hardened_lab.append(lab_copy)

    # Deterministic Risk Radar scoring for Unclear, Missing, or conflicted items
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
            "Explainable Risk Radar scoring via status, impact, dependency, and conflict criteria",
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


def _consequence_for_req(req: RequirementItem, blocked: list[str], is_conflicted: bool) -> str:
    if req.classification == "Missing":
        if req.category == "timeline":
            return (
                "Leaving the target launch date or milestones undefined prevents realistic sprint planning "
                "and risks silent deadline mismatch."
            )
        if req.category == "budget":
            return (
                "Without a budget ceiling or phase-1 boundary, the team cannot calibrate custom build effort "
                "vs. lightweight MVP trade-offs."
            )
        if req.category == "responsibility":
            return (
                "Unclear ownership of copy, media, or account credentials is a primary cause of blocked QA and delayed launches."
            )
        if req.category == "constraint":
            return (
                "Missing technical or hosting constraints can force late architectural rework or unexpected infrastructure costs."
            )
        return (
            "Without explicit completion or acceptance criteria, client and builder may disagree on when the deliverable is done."
        )

    parts: list[str] = []
    if req.ambiguity_reason:
        parts.append(req.ambiguity_reason.rstrip("."))
    else:
        parts.append(f"Multiple interpretations exist for '{req.title}'")
    if blocked:
        parts.append(
            f"Leaving this unresolved also stalls {len(blocked)} dependent decision(s) ({', '.join(blocked[:2])})"
        )
    if is_conflicted:
        parts.append("Directly tied to a conflicting expectation that could cause rework if built as-is")
    return ". ".join(parts) + "."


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
        is_conflicted = r.id in conflict_req_ids or bool(r.conflict_with)
        if r.classification == "Confirmed" and not is_conflicted:
            continue

        factors: list[RiskScoreFactor] = []

        # Criterion 1: Uncertainty / Gap Type (max 38)
        if r.classification == "Missing":
            status_pts = 38
            factors.append(
                RiskScoreFactor(
                    label="Missing Decision",
                    points=status_pts,
                    detail="Completely omitted from the request; team has zero baseline.",
                )
            )
        elif r.classification == "Unclear":
            status_pts = 34
            factors.append(
                RiskScoreFactor(
                    label="Ambiguous Wording",
                    points=status_pts,
                    detail="Stated in request but open to multiple incompatible meanings.",
                )
            )
        else:
            status_pts = 20
            factors.append(
                RiskScoreFactor(
                    label="Conflicted Requirement",
                    points=status_pts,
                    detail="Stated item conflicts with another timeline or scope constraint.",
                )
            )

        # Criterion 2: Project Impact Level (max 32)
        if r.impact_level == "High":
            impact_pts = 32
        elif r.impact_level == "Medium":
            impact_pts = 18
        else:
            impact_pts = 8
        factors.append(
            RiskScoreFactor(
                label=f"{r.impact_level} Scope/Delivery Impact",
                points=impact_pts,
                detail=f"Affects {_impact_area_for_category(r.category).lower()} effort or architecture.",
            )
        )

        # Criterion 3: Downstream Dependency Weight (max 16)
        blocked = dependents.get(r.id, [])
        dep_pts = min(len(blocked) * 8, 16)
        if dep_pts > 0:
            factors.append(
                RiskScoreFactor(
                    label="Downstream Dependencies",
                    points=dep_pts,
                    detail=f"Shapes {len(blocked)} downstream item(s): {', '.join(blocked[:2])}.",
                )
            )

        # Criterion 4: Conflict Exposure (max 14)
        conflict_pts = 14 if is_conflicted else 0
        if conflict_pts > 0:
            factors.append(
                RiskScoreFactor(
                    label="Active Conflict Exposure",
                    points=conflict_pts,
                    detail="Involved in a detected scope, budget, or timeline contradiction.",
                )
            )

        score = min(99, max(20, sum(f.points for f in factors)))
        severity = _severity_from_score(score)
        consequence = _consequence_for_req(r, blocked, is_conflicted)

        breakdown_str = " + ".join(f"{f.label} ({f.points})" for f in factors)
        rationale = f"{severity} ({score}/100) = {breakdown_str}."

        risks.append(
            RiskRadarItem(
                id=f"risk-{r.id}",
                requirement_id=r.id,
                title=r.title,
                classification=r.classification,
                source_quote=r.source_quote if r.quote_verified else None,
                risk_score=score,
                severity=severity,
                impact_area=_impact_area_for_category(r.category),
                consequence=consequence,
                dependency_count=len(blocked),
                blocked_items=blocked,
                score_factors=factors,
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

        why_text = risk.consequence or (
            req.ambiguity_reason
            or f"Clarifies {risk.impact_area.lower()} before committing to a timeline or build plan."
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
