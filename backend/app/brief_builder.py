from __future__ import annotations

import re
from typing import Optional

from app.schemas import (
    BaselineMatchStatus,
    BriefGenerateRequest,
    BriefResponse,
    ChecklistItem,
    InterpretationLabItem,
    RequirementItem,
    ScopeChangeItem,
    ScopeCompareRequest,
    ScopeCompareResponse,
)
from app.validator import verify_source_quote


def generate_brief(payload: BriefGenerateRequest) -> BriefResponse:
    """
    Deterministically compile the editable brief and deliverables checklist.
    Responsible AI rule: ONLY items resolved as `confirmed_by_client` enter confirmed sections.
    Any unresolved / awaiting_confirmation items are clearly separated as 'To be confirmed'.
    """
    lab_by_req: dict[str, InterpretationLabItem] = {
        lab.requirement_id: lab for lab in payload.interpretation_lab
    }

    confirmed_summary: list[str] = []
    confirmed_deliverables: list[ChecklistItem] = []
    constraints_and_timeline: list[str] = []
    responsibilities: list[str] = []
    to_be_confirmed: list[str] = []
    not_applicable_items: list[str] = []

    for req in payload.requirements:
        display_text = _resolved_text(req, lab_by_req.get(req.id))

        if req.resolution_status == "not_applicable":
            not_applicable_items.append(f"{req.title} (Marked not applicable)")
            continue

        if req.resolution_status == "confirmed_by_client":
            if req.category in ("deliverable", "feature"):
                confirmed_summary.append(display_text)
                confirmed_deliverables.append(
                    ChecklistItem(
                        id=req.id,
                        title=req.title,
                        category=req.category,
                        status="Confirmed",
                        detail=display_text,
                        source_quote=req.source_quote if req.quote_verified else None,
                    )
                )
            elif req.category in ("constraint", "timeline", "budget"):
                constraints_and_timeline.append(display_text)
            elif req.category == "responsibility":
                responsibilities.append(display_text)
            else:
                confirmed_summary.append(display_text)
        else:
            status_note = (
                "Awaiting client confirmation"
                if req.resolution_status == "awaiting_confirmation"
                else "To be confirmed"
            )
            tbc_line = f"[{status_note}] {req.title}: {req.ambiguity_reason or req.description}"
            to_be_confirmed.append(tbc_line)

            if req.category in ("deliverable", "feature"):
                confirmed_deliverables.append(
                    ChecklistItem(
                        id=req.id,
                        title=req.title,
                        category=req.category,
                        status="To be confirmed",
                        detail=f"To be confirmed — {req.ambiguity_reason or req.description}",
                        source_quote=req.source_quote if req.quote_verified else None,
                    )
                )

    markdown = _render_markdown_brief(
        payload=payload,
        confirmed_summary=confirmed_summary,
        confirmed_deliverables=confirmed_deliverables,
        constraints_and_timeline=constraints_and_timeline,
        responsibilities=responsibilities,
        to_be_confirmed=to_be_confirmed,
        not_applicable_items=not_applicable_items,
    )

    return BriefResponse(
        project_title=payload.project_title,
        confirmed_summary=confirmed_summary,
        confirmed_deliverables=confirmed_deliverables,
        constraints_and_timeline=constraints_and_timeline,
        responsibilities=responsibilities,
        to_be_confirmed=to_be_confirmed,
        not_applicable_items=not_applicable_items,
        custom_notes=payload.custom_notes,
        markdown_export=markdown,
    )


def _resolved_text(req: RequirementItem, lab: Optional[InterpretationLabItem]) -> str:
    if req.user_edited_text and req.user_edited_text.strip():
        return req.user_edited_text.strip()
    if req.confirmed_meaning and req.confirmed_meaning.strip():
        return req.confirmed_meaning.strip()
    if lab and lab.selected_option_id:
        for opt in lab.options:
            if opt.id == lab.selected_option_id:
                return f"{req.title} — {opt.label}: {opt.meaning}"
    return f"{req.title}: {req.description}"


def _render_markdown_brief(
    payload: BriefGenerateRequest,
    confirmed_summary: list[str],
    confirmed_deliverables: list[ChecklistItem],
    constraints_and_timeline: list[str],
    responsibilities: list[str],
    to_be_confirmed: list[str],
    not_applicable_items: list[str],
) -> str:
    lines: list[str] = [
        f"# Project Brief: {payload.project_title}",
        f"**Client:** {payload.client_name}  |  **Prepared by:** {payload.prepared_by}",
        "",
        "## 1. Confirmed Scope & Features",
    ]
    if confirmed_summary:
        for item in confirmed_summary:
            lines.append(f"- {item}")
    else:
        lines.append("- *To be confirmed — no features confirmed yet.*")

    lines.extend(["", "## 2. Deliverables Checklist"])
    if confirmed_deliverables:
        for d in confirmed_deliverables:
            box = "[x]" if d.status == "Confirmed" else "[ ]"
            badge = "Confirmed" if d.status == "Confirmed" else "To be confirmed"
            lines.append(f"- {box} **{d.title}** ({badge}) — {d.detail}")
    else:
        lines.append("- [ ] *To be confirmed*")

    lines.extend(["", "## 3. Constraints, Timeline & Budget"])
    if constraints_and_timeline:
        for c in constraints_and_timeline:
            lines.append(f"- {c}")
    else:
        lines.append("- *To be confirmed*")

    lines.extend(["", "## 4. Content & Team Responsibilities"])
    if responsibilities:
        for r in responsibilities:
            lines.append(f"- {r}")
    else:
        lines.append("- *To be confirmed*")

    lines.extend(["", "## 5. Open Decisions (To Be Confirmed Before Commitment)"])
    if to_be_confirmed:
        for open_item in to_be_confirmed:
            lines.append(f"- {open_item}")
    else:
        lines.append("- None — all tracked decisions have been resolved.")

    if not_applicable_items:
        lines.extend(["", "## 6. Excluded / Not Applicable"])
        for na in not_applicable_items:
            lines.append(f"- {na}")

    if payload.custom_notes.strip():
        lines.extend(["", "## Additional Notes", payload.custom_notes.strip()])

    lines.extend(
        [
            "",
            "---",
            "*Generated with BriefReady. Unresolved items remain marked 'To be confirmed' until explicitly approved by the client.*",
        ]
    )
    return "\n".join(lines)


def _baseline_evidence_for_req(req: RequirementItem) -> tuple[BaselineMatchStatus, str]:
    status: BaselineMatchStatus = (
        "Confirmed" if req.resolution_status == "confirmed_by_client" else "To be confirmed"
    )
    detail = req.user_edited_text or req.confirmed_meaning or req.description
    if req.source_quote:
        return status, f"{req.title} ({status}): \"{req.source_quote}\""
    return status, f"{req.title} ({status}): {detail}"


def compare_scope_deterministic(
    payload: ScopeCompareRequest,
    fallback_reason: Optional[str] = None,
) -> ScopeCompareResponse:
    """
    Deterministic Scope Guard comparison between an existing baseline and a follow-up message.
    Verifies every extracted quote against `payload.follow_up_message`, links evidence from
    both the follow-up message and the agreed brief/baseline, and never auto-approves changes.
    """
    msg = payload.follow_up_message.strip()
    raw_clauses = [
        c.strip()
        for c in re.split(
            r"(?<=[.!?])\s+|\n+|;\s*|,\s+(?=(?:and|also|plus|role-based|we|our|with|but|instead|keep)\b)",
            msg,
            flags=re.IGNORECASE,
        )
        if c.strip()
    ]
    if not raw_clauses:
        raw_clauses = [msg]

    # Deduplicate identical clauses
    clauses: list[str] = []
    seen_c: set[str] = set()
    for c in raw_clauses:
        k = re.sub(r"\s+", " ", c).strip().lower()
        if k and k not in seen_c:
            seen_c.add(k)
            clauses.append(c)

    baseline_entries: list[tuple[RequirementItem, str]] = [
        (
            r,
            f"{r.title} {r.description} {r.source_quote or ''} {r.confirmed_meaning or ''} {r.user_edited_text or ''}".lower(),
        )
        for r in payload.baseline_requirements
        if r.resolution_status != "not_applicable"
    ]

    changes: list[ScopeChangeItem] = []
    for idx, clause in enumerate(clauses, start=1):
        lower = clause.lower()
        verified, recovered = verify_source_quote(msg, clause)
        matched_req, overlap_count = _find_best_baseline_match(lower, baseline_entries)

        if matched_req is not None:
            b_status, b_evidence = _baseline_evidence_for_req(matched_req)
        else:
            b_status, b_evidence = "Not in baseline", None

        # 1. Explicit removal / cancellation / contradiction
        if re.search(r"\b(forget|drop|remove|cancel|skip|won't have|no longer|instead of)\b", lower):
            changes.append(
                ScopeChangeItem(
                    id=f"sc-{idx}",
                    title=f"Removal / Contradiction: {_short(clause)}",
                    status="Conflict" if matched_req else "Modified",
                    source_quote=recovered,
                    quote_verified=verified,
                    related_baseline_title=matched_req.title if matched_req else None,
                    baseline_evidence=b_evidence or "No direct match in baseline; alters prior expectation.",
                    baseline_status=b_status,
                    explanation=(
                        f"Follow-up message drops or contradicts baseline item '{matched_req.title}'."
                        if matched_req
                        else "Follow-up message withdraws or replaces a previously expected item."
                    ),
                    impact_summary="Reduces or alters agreed deliverables; requires brief revision before work continues.",
                    recommended_action="Confirm removal with the client and mark the baseline item Not Applicable.",
                    auto_approved=False,
                )
            )
            continue

        # 2. Deadline / accelerated timeline shift
        is_deadline = bool(
            re.search(
                r"\b(friday|monday|tuesday|wednesday|thursday|saturday|sunday|tomorrow|weeks?|dates?|deadline|earlier|sooner|by next)\b",
                lower,
            )
        )
        if is_deadline:
            timeline_req = matched_req or next(
                (r for r, _ in baseline_entries if r.category == "timeline"),
                None,
            )
            if timeline_req:
                t_status, t_evidence = _baseline_evidence_for_req(timeline_req)
            else:
                t_status, t_evidence = "Not in baseline", "No concrete calendar deadline was confirmed in the baseline."
            changes.append(
                ScopeChangeItem(
                    id=f"sc-{idx}",
                    title=f"Timeline Conflict / Shift: {_short(clause)}",
                    status="Conflict",
                    source_quote=recovered,
                    quote_verified=verified,
                    related_baseline_title=timeline_req.title if timeline_req else "Timeline & Launch Target",
                    baseline_evidence=t_evidence,
                    baseline_status=t_status,
                    explanation="Introduces a fixed or tighter delivery deadline against the current baseline scope.",
                    impact_summary="Compresses schedule; may conflict with existing feature scope unless phased.",
                    recommended_action="Validate feasibility against confirmed scope and propose phased delivery if needed.",
                    auto_approved=False,
                )
            )
            continue

        # 3. Platform / technical stack switch or explicit modification
        is_modification = bool(re.search(r"\b(instead|switch|move to|change to|replace|early|ready tomorrow|updated)\b", lower))
        if is_modification:
            changes.append(
                ScopeChangeItem(
                    id=f"sc-{idx}",
                    title=f"Scope Modification: {_short(clause)}",
                    status="Modified",
                    source_quote=recovered,
                    quote_verified=verified,
                    related_baseline_title=matched_req.title if matched_req else None,
                    baseline_evidence=b_evidence or "Modifies an earlier delivery or responsibility assumption.",
                    baseline_status=b_status,
                    explanation=(
                        f"Updates timing, ownership, or approach for '{matched_req.title}'."
                        if matched_req
                        else "Modifies a project constraint or responsibility compared to the original brief."
                    ),
                    impact_summary="Changes assumptions or sequencing in the agreed brief.",
                    recommended_action="Review dependency impact and update the editable brief manually if accepted.",
                    auto_approved=False,
                )
            )
            continue

        # 4. Explicit new feature addition cues (even if touching an existing module like client portal)
        has_addition_cue = bool(
            re.search(
                r"\b(also need|we also|also want|add |adding |plus |new |stripe|billing|subscription|role-based|"
                r"whatsapp|apple health|google fit|live tracking|same-day|pdf progress)\b",
                lower,
            )
        )
        if has_addition_cue:
            changes.append(
                ScopeChangeItem(
                    id=f"sc-{idx}",
                    title=f"New Scope Addition: {_short(clause)}",
                    status="Added",
                    source_quote=recovered,
                    quote_verified=verified,
                    related_baseline_title=matched_req.title if matched_req else None,
                    baseline_evidence=(
                        b_evidence
                        if matched_req
                        else "Not present in the initial agreed brief or confirmed deliverables."
                    ),
                    baseline_status=b_status,
                    explanation=(
                        f"Adds new capability beyond what was confirmed in '{matched_req.title}'."
                        if matched_req
                        else "Introduces new functionality or deliverables not included in the baseline brief."
                    ),
                    impact_summary="Increases engineering, testing, and integration effort outside baseline scope.",
                    recommended_action="Estimate additional effort and confirm whether this is a Phase-1 change order or Phase-2 item.",
                    auto_approved=False,
                )
            )
            continue

        # 5. Overlap with existing baseline without modification or new additions
        if matched_req is not None and overlap_count >= 1:
            changes.append(
                ScopeChangeItem(
                    id=f"sc-{idx}",
                    title=f"Covered by Baseline: {_short(clause)}",
                    status="Existing",
                    source_quote=recovered,
                    quote_verified=verified,
                    related_baseline_title=matched_req.title,
                    baseline_evidence=b_evidence,
                    baseline_status=b_status,
                    explanation=f"Aligns with '{matched_req.title}', which is already tracked in the baseline brief.",
                    impact_summary="No new scope added; covered under existing baseline.",
                    recommended_action="Keep existing baseline item; no scope change required.",
                    auto_approved=False,
                )
            )
        else:
            changes.append(
                ScopeChangeItem(
                    id=f"sc-{idx}",
                    title=f"Unmatched New Request: {_short(clause)}",
                    status="Added",
                    source_quote=recovered,
                    quote_verified=verified,
                    related_baseline_title=None,
                    baseline_evidence="Not found in the agreed brief or baseline requirements.",
                    baseline_status="Not in baseline",
                    explanation="Introduces a requirement not traceable to any confirmed item in the baseline brief.",
                    impact_summary="Potential unestimated scope addition.",
                    recommended_action="Clarify priority and approve/defer before adding to active deliverables.",
                    auto_approved=False,
                )
            )

    summary = {
        "Added": sum(1 for c in changes if c.status == "Added"),
        "Modified": sum(1 for c in changes if c.status == "Modified"),
        "Conflict": sum(1 for c in changes if c.status == "Conflict"),
        "Existing": sum(1 for c in changes if c.status == "Existing"),
    }

    return ScopeCompareResponse(
        mode="demo",
        fallback_triggered=bool(fallback_reason),
        fallback_reason=fallback_reason,
        follow_up_message=msg,
        changes=changes,
        summary=summary,
    )


def _find_best_baseline_match(
    clause_lower: str, baseline_entries: list[tuple[RequirementItem, str]]
) -> tuple[Optional[RequirementItem], int]:
    stop = {
        "with", "that", "this", "from", "have", "need", "want", "also", "will",
        "into", "your", "their", "for", "and", "the", "keep", "make", "sure", "just",
    }
    tokens = {
        w for w in re.findall(r"[a-z]{3,}", clause_lower) if w not in stop
    }
    best_req: Optional[RequirementItem] = None
    best_overlap = 0
    for req, blob in baseline_entries:
        overlap = sum(1 for t in tokens if t in blob)
        if overlap > best_overlap:
            best_overlap = overlap
            best_req = req
    return (best_req, best_overlap) if best_overlap >= 1 else (None, 0)


def _short(text: str) -> str:
    words = text.strip().rstrip(".!?").split()
    return " ".join(words[:7]) + ("..." if len(words) > 7 else "")
