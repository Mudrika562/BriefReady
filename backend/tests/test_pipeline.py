from __future__ import annotations

import httpx
from fastapi.testclient import TestClient

from app import ai_pipeline
from app.main import app
from app.schemas import InterpretationLabItem, InterpretationOption, RequirementItem
from app.validator import validate_and_harden_analysis


client = TestClient(app)


def test_health_and_cors():
    res = client.get("/api/health", headers={"Origin": "https://briefready-app.vercel.app"})
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["demo_mode_available"] is True
    assert res.headers.get("access-control-allow-origin") == "https://briefready-app.vercel.app"

    local_res = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert local_res.status_code == 200
    assert local_res.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_all_three_curated_samples():
    samples = client.get("/api/samples").json()
    assert len(samples) == 3

    for sample in samples:
        res = client.post(
            "/api/analyze",
            json={
                "request_text": sample["request_text"],
                "use_demo": True,
                "sample_id": sample["id"],
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["mode"] == "demo"
        assert data["fallback_triggered"] is False
        assert data["summary_stats"]["confirmed_count"] >= 1
        assert data["summary_stats"]["unclear_count"] >= 1
        assert data["summary_stats"]["missing_count"] >= 1
        assert len(data["interpretation_lab"]) >= 2
        assert len(data["risk_radar"]) >= 2
        assert len(data["clarification_questions"]) >= 2

        for req in data["requirements"]:
            if req["classification"] == "Missing":
                assert req["source_quote"] is None
                assert req["quote_verified"] is False
            if req["classification"] == "Confirmed":
                assert req["quote_verified"] is True
                assert req["source_quote"] in sample["request_text"]

        for risk in data["risk_radar"]:
            assert risk["consequence"]
            assert len(risk["score_factors"]) >= 2
            assert risk["rationale"]


def test_multi_ambiguity_and_repeated_sentences():
    text = (
        "We need a modern, premium website with a simple admin panel ASAP. "
        "We need a modern, premium website with a simple admin panel ASAP. "
        "Users must sign up with email and download invoices."
    )
    res = client.post("/api/analyze", json={"request_text": text, "use_demo": True})
    assert res.status_code == 200
    data = res.json()
    # Should detect multiple distinct ambiguities even inside one sentence without duplicating identical lines
    phrases = [item["ambiguous_phrase"].lower() for item in data["interpretation_lab"]]
    assert len(phrases) >= 2
    assert any(p in ("modern", "premium") for p in phrases)
    assert any("simple" in p or "admin panel" in p or "asap" in p for p in phrases)
    for lab in data["interpretation_lab"]:
        assert lab["deliverable_difference"]
        assert all(opt["is_confirmed"] is False for opt in lab["options"])


def test_hostile_input_validation_and_low_signal():
    # Empty, whitespace-only, short, and oversized inputs must fail validation cleanly (422)
    for bad in ["", "                    ", "short text", "x" * 15001]:
        r = client.post("/api/analyze", json={"request_text": bad, "use_demo": True})
        assert r.status_code == 422

    # Special characters & gibberish must NOT crash or invent deliverables
    gibberish = "asdf qwer zxcv 12345 !@#$%^&*() <script>alert(1)</script> ???"
    r_gib = client.post("/api/analyze", json={"request_text": gibberish, "use_demo": True})
    assert r_gib.status_code == 200
    gib_data = r_gib.json()
    assert gib_data["low_signal_warning"] is not None
    assert gib_data["summary_stats"]["confirmed_count"] == 0
    assert gib_data["summary_stats"]["missing_count"] >= 3


def test_safeguard_strips_fabricated_quotes_and_downgrades():
    original = "We want a landing page hosted on Vercel."
    reqs = [
        RequirementItem(
            id="r1",
            title="Fabricated quote confirmed item",
            description="Claims something not in request",
            category="feature",
            classification="Confirmed",
            resolution_status="confirmed_by_client",
            source_quote="This quote was hallucinated by an LLM",
            impact_level="High",
        ),
        RequirementItem(
            id="r2",
            title="Missing budget",
            description="No budget stated",
            category="budget",
            classification="Missing",
            resolution_status="confirmed_by_client",
            source_quote="Should be stripped",
            impact_level="High",
        ),
    ]
    lab = [
        InterpretationLabItem(
            requirement_id="r1",
            ambiguous_phrase="landing page",
            source_quote="Hallucinated quote",
            why_it_matters="Test",
            clarification_question="Test?",
            options=[
                InterpretationOption(
                    id="o1",
                    label="Option A",
                    meaning="Meaning A",
                    scope_impact="Impact A",
                    timeline_effort="Low",
                )
            ],
        )
    ]

    hardened_reqs, hardened_lab, risks, _, _, report = validate_and_harden_analysis(
        original_text=original,
        requirements=reqs,
        conflicts=[],
        interpretation_lab=lab,
        stages_executed=["test"],
    )

    assert hardened_reqs[0].classification == "Unclear"
    assert hardened_reqs[0].quote_verified is False
    assert hardened_reqs[0].source_quote is None
    assert hardened_reqs[0].resolution_status == "unconfirmed"

    assert hardened_reqs[1].source_quote is None
    assert hardened_reqs[1].resolution_status == "unconfirmed"
    assert report.quotes_downgraded == 1
    assert report.missing_quotes_stripped == 1
    assert hardened_lab[0].options[0].is_confirmed is False
    assert len(risks) == 2


def test_brief_generation_and_scope_guard_evidence():
    samples = client.get("/api/samples").json()
    analysis = client.post(
        "/api/analyze",
        json={
            "request_text": samples[0]["request_text"],
            "use_demo": True,
            "sample_id": samples[0]["id"],
        },
    ).json()

    # Confirm one unclear item via user_edited_text and mark another not_applicable
    reqs = analysis["requirements"]
    reqs[2]["resolution_status"] = "confirmed_by_client"
    reqs[2]["confirmed_meaning"] = "Option A: Clean SaaS Design System"
    reqs[8]["resolution_status"] = "not_applicable"

    brief_res = client.post(
        "/api/brief/generate",
        json={
            "project_title": analysis["project_title_suggestion"],
            "client_name": "Acme Analytics",
            "prepared_by": "Team Cipher",
            "original_text": analysis["original_text"],
            "requirements": reqs,
            "interpretation_lab": analysis["interpretation_lab"],
            "custom_notes": "Phase 1 targets investor demo.",
        },
    )
    assert brief_res.status_code == 200
    brief = brief_res.json()
    assert len(brief["to_be_confirmed"]) >= 1
    assert len(brief["not_applicable_items"]) == 1
    assert "To be confirmed" in brief["markdown_export"]
    assert "Option A: Clean SaaS Design System" in brief["markdown_export"]

    follow_up = (
        samples[0]["follow_up_example"]
        + " Keep the pricing page on Vercel as agreed."
    )
    scope_res = client.post(
        "/api/scope-guard/compare",
        json={
            "baseline_requirements": reqs,
            "follow_up_message": follow_up,
            "agreed_brief_summary": brief["confirmed_summary"],
            "use_demo": True,
        },
    )
    assert scope_res.status_code == 200
    scope = scope_res.json()
    statuses = {c["status"] for c in scope["changes"]}
    assert "Added" in statuses
    assert "Conflict" in statuses
    assert "Existing" in statuses
    for change in scope["changes"]:
        assert change["auto_approved"] is False
        assert change["quote_verified"] is True
        assert change["baseline_evidence"] is not None


def test_live_ai_failure_triggers_honest_deterministic_fallback(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "fake-test-key-never-called")

    async def failing_llm(*args, **kwargs):
        raise httpx.TimeoutException("Simulated timeout")

    monkeypatch.setattr(ai_pipeline, "_call_llm_json", failing_llm)

    res = client.post(
        "/api/analyze",
        json={
            "request_text": "We need a modern client portal with invoice downloads ASAP.",
            "use_demo": False,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["mode"] == "demo"
    assert data["fallback_triggered"] is True
    assert "timed out" in data["fallback_reason"].lower()

    scope_res = client.post(
        "/api/scope-guard/compare",
        json={
            "baseline_requirements": data["requirements"],
            "follow_up_message": "We also need Stripe billing next Friday.",
            "use_demo": False,
        },
    )
    assert scope_res.status_code == 200
    scope_data = scope_res.json()
    assert scope_data["mode"] == "demo"
    assert scope_data["fallback_triggered"] is True
