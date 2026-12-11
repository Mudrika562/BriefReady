from __future__ import annotations

import re
from typing import Optional

from app.schemas import (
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


def compare_scope_deterministic(
    payload: ScopeCompareRequest,
) -> ScopeCompareResponse:
    """
    Deterministic Scope Guard comparison between an existing baseline and a follow-up message.
    Verifies every extracted quote against `payload.follow_up_message`.
    """
    msg = payload.follow_up_message.strip()
    clauses = [
        c.strip()
        for c in re.split(r"(?<=[.!?])\s+|\n+|;\s*|,\s+(?=(?:and|also|plus|role-based|we|our|with)\b)", msg, flags=re.IGNORECASE)
        if c.strip()
    ]
    if not clauses:
        clauses = [msg]

    baseline_titles = [
        (r.id, r.title, f"{r.title} {r.description}".lower())
        for r in payload.baseline_requirements
    ]

    changes: list[ScopeChangeItem] = []
    for idx, clause in enumerate(clauses, start=1):
        lower = clause.lower()
        verified, recovered = verify_source_quote(msg, clause)

        # Check explicit removal / cancellation or deadline conflict
        if any(w in lower for w in ["forget", "drop", "remove", "cancel", "skip", "won't have"]):
            related = _find_best_baseline_match(lower, baseline_titles)
            changes.append(
                ScopeChangeItem(
                    id=f"sc-{idx}",
                    title=f"Removal / Change: {_short(clause)}",
                    status="Conflict" if related else "Modified",
                    source_quote=recovered,
                    quote_verified=verified,
                    related_baseline_title=related,
                    explanation="Follow-up message removes or contradicts an earlier scope item.",
                    recommended_action="Confirm removal in the brief and mark the baseline item Not Applicable.",
                )
            )
            continue

        # Check explicit addition phrases first unless a deadline/removal is present
        is_deadline = bool(re.search(r"\b(friday|monday|tuesday|wednesday|thursday|saturday|sunday|tomorrow|weeks?|dates?|deadline|earlier)\b", lower))
        if any(w in lower for w in ["also need", "we also", "add ", "plus "]) and not is_deadline:
            related = _find_best_baseline_match(lower, baseline_titles)
            changes.append(
                ScopeChangeItem(
                    id=f"sc-{idx}",
                    title=f"New Scope Addition: {_short(clause)}",
                    status="Added",
                    source_quote=recovered,
                    quote_verified=verified,
                    related_baseline_title=related,
                    explanation="Introduces new functionality or deliverables not confirmed in the original brief.",
                    recommended_action="Estimate additional effort and confirm whether this belongs in v1 or Phase 2.",
                )
            )
            continue

        # Check deadline / modification words
        if is_deadline or any(w in lower for w in ["instead", "change to", "replace"]):
            related = _find_best_baseline_match(lower, baseline_titles)
            changes.append(
                ScopeChangeItem(
                    id=f"sc-{idx}",
                    title=f"Timeline / Scope Update: {_short(clause)}",
                    status="Conflict" if is_deadline else "Modified",
                    source_quote=recovered,
                    quote_verified=verified,
                    related_baseline_title=related or ("Timeline & Launch Target" if is_deadline else None),
                    explanation=(
                        "Introduces a tighter or altered delivery expectation compared to the baseline."
                        if is_deadline
                        else "Modifies an existing requirement or responsibility."
                    ),
                    recommended_action="Review delivery impact before accepting the updated constraint.",
                )
            )
            continue

        # Check overlap with baseline vs new addition
        related = _find_best_baseline_match(lower, baseline_titles)
        if related and not any(w in lower for w in ["also", "add", "plus", "new", "stripe", "billing", "role-based", "whatsapp", "sync", "pdf"]):
            changes.append(
                ScopeChangeItem(
                    id=f"sc-{idx}",
                    title=f"Matches Baseline: {_short(clause)}",
                    status="Existing",
                    source_quote=recovered,
                    quote_verified=verified,
                    related_baseline_title=related,
                    explanation="Aligns with a requirement already captured in the baseline brief.",
                    recommended_action="No scope change required; keep existing baseline item.",
                )
            )
        else:
            changes.append(
                ScopeChangeItem(
                    id=f"sc-{idx}",
                    title=f"New Scope Addition: {_short(clause)}",
                    status="Added",
                    source_quote=recovered,
                    quote_verified=verified,
                    related_baseline_title=related,
                    explanation="Introduces new functionality or deliverables not confirmed in the original brief.",
                    recommended_action="Estimate additional effort and confirm whether this belongs in v1 or Phase 2.",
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
        follow_up_message=msg,
        changes=changes,
        summary=summary,
    )


def _find_best_baseline_match(
    clause_lower: str, baseline_titles: list[tuple[str, str, str]]
) -> Optional[str]:
    stop = {"with", "that", "this", "from", "have", "need", "want", "also", "will", "into", "your", "their", "for", "and", "the"}
    tokens = {
        w for w in re.findall(r"[a-z]{4,}", clause_lower) if w not in stop
    }
    best_title = None
    best_overlap = 0
    for _, title, blob in baseline_titles:
        overlap = sum(1 for t in tokens if t in blob)
        if overlap > best_overlap:
            best_overlap = overlap
            best_title = title
    return best_title if best_overlap >= 1 else None


def _short(text: str) -> str:
    words = text.strip().rstrip(".!?").split()
    return " ".join(words[:7]) + ("..." if len(words) > 7 else "")
