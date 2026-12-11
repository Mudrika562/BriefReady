from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.schemas import InterpretationLabItem, InterpretationOption, RequirementItem
from app.validator import validate_and_harden_analysis


client = TestClient(app)


def test_health_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["demo_mode_available"] is True


def test_samples_and_demo_analysis():
    samples = client.get("/api/samples").json()
    assert len(samples) == 3

    res = client.post(
        "/api/analyze",
        json={
            "request_text": samples[0]["request_text"],
            "use_demo": True,
            "sample_id": samples[0]["id"],
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["mode"] == "demo"
    assert data["summary_stats"]["confirmed_count"] >= 1
    assert data["summary_stats"]["unclear_count"] >= 1
    assert data["summary_stats"]["missing_count"] >= 1
    assert len(data["interpretation_lab"]) >= 1
    assert len(data["risk_radar"]) >= 1
    assert len(data["clarification_questions"]) >= 1

    # Verify every Confirmed/Unclear item quote exists in original text and Missing items have None
    for req in data["requirements"]:
        if req["classification"] == "Missing":
            assert req["source_quote"] is None
            assert req["quote_verified"] is False
        if req["classification"] == "Confirmed":
            assert req["quote_verified"] is True
            assert req["source_quote"] in samples[0]["request_text"]


def test_custom_text_demo_analysis():
    custom = (
        "We need a sleek, modern web portal built in React ASAP. "
        "Users should log in with email and download invoices."
    )
    res = client.post("/api/analyze", json={"request_text": custom, "use_demo": True})
    assert res.status_code == 200
    data = res.json()
    assert data["summary_stats"]["unclear_count"] >= 1
    assert data["summary_stats"]["missing_count"] >= 1
    assert len(data["interpretation_lab"]) >= 1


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

    hardened_reqs, hardened_lab, _, _, _, report = validate_and_harden_analysis(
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


def test_brief_generation_and_scope_guard():
    samples = client.get("/api/samples").json()
    analysis = client.post(
        "/api/analyze",
        json={
            "request_text": samples[0]["request_text"],
            "use_demo": True,
            "sample_id": samples[0]["id"],
        },
    ).json()

    brief_res = client.post(
        "/api/brief/generate",
        json={
            "project_title": analysis["project_title_suggestion"],
            "client_name": "Acme Analytics",
            "prepared_by": "Team Cipher",
            "original_text": analysis["original_text"],
            "requirements": analysis["requirements"],
            "interpretation_lab": analysis["interpretation_lab"],
            "custom_notes": "Phase 1 targets investor demo.",
        },
    )
    assert brief_res.status_code == 200
    brief = brief_res.json()
    assert len(brief["to_be_confirmed"]) >= 1
    assert "To be confirmed" in brief["markdown_export"]

    scope_res = client.post(
        "/api/scope-guard/compare",
        json={
            "baseline_requirements": analysis["requirements"],
            "follow_up_message": samples[0]["follow_up_example"],
            "use_demo": True,
        },
    )
    assert scope_res.status_code == 200
    scope = scope_res.json()
    assert len(scope["changes"]) >= 2
    assert any(c["status"] in ("Added", "Conflict", "Modified") for c in scope["changes"])
