from __future__ import annotations

import re
import uuid
from typing import Optional

from app.samples import SAMPLES
from app.schemas import (
    AnalyzeResponse,
    ConflictItem,
    InterpretationLabItem,
    InterpretationOption,
    RequirementItem,
)
from app.validator import validate_and_harden_analysis


RESPONSIBLE_AI_NOTICE = (
    "BriefReady surfaces evidence, highlights ambiguity, and presents plausible interpretations as "
    "unconfirmed possibilities—never as approved scope, guaranteed timelines, or client commitments. "
    "Human confirmation is required before finalizing the brief."
)


def analyze_in_demo_mode(
    request_text: str, sample_id: Optional[str] = None
) -> AnalyzeResponse:
    """
    Zero-API-key deterministic analyzer for judges and offline testing.
    Uses rich curated scenarios when matching a sample request, and falls back
    to a general deterministic NLP-heuristic analyzer for any custom pasted text.
    """
    text = request_text.strip()

    matched_sample_id = None
    for s in SAMPLES:
        if (sample_id and s.id == sample_id and text == s.request_text.strip()) or (
            text == s.request_text.strip()
        ):
            matched_sample_id = s.id
            break

    if matched_sample_id == "saas-portal":
        title, reqs, conflicts, lab = _curated_saas_portal()
        low_signal_warning = None
    elif matched_sample_id == "bakery-ecommerce":
        title, reqs, conflicts, lab = _curated_bakery_ecommerce()
        low_signal_warning = None
    elif matched_sample_id == "fitness-mvp":
        title, reqs, conflicts, lab = _curated_fitness_mvp()
        low_signal_warning = None
    else:
        title, reqs, conflicts, lab, low_signal_warning = _heuristic_analyze(text)

    stages = [
        "Stage 1: Candidate requirement & span extraction (Demo Engine)",
        "Stage 2: Three-state classification & conflict detection",
        "Stage 3: Interpretation Lab alternatives for unclear items",
        "Stage 4: Deterministic quote verification & Risk Radar ranking",
    ]

    hardened_reqs, hardened_lab, risks, questions, stats, validation = (
        validate_and_harden_analysis(
            original_text=request_text,
            requirements=reqs,
            conflicts=conflicts,
            interpretation_lab=lab,
            stages_executed=stages,
        )
    )

    return AnalyzeResponse(
        analysis_id=f"demo-{uuid.uuid4().hex[:8]}",
        mode="demo",
        model_used="BriefReady Deterministic Demo Engine (No API Key Required)",
        fallback_triggered=False,
        fallback_reason=None,
        low_signal_warning=low_signal_warning,
        original_text=request_text,
        project_title_suggestion=title,
        summary_stats=stats,
        requirements=hardened_reqs,
        conflicts=conflicts,
        interpretation_lab=hardened_lab,
        risk_radar=risks,
        clarification_questions=questions,
        validation_report=validation,
        responsible_ai_notice=RESPONSIBLE_AI_NOTICE,
    )


def _curated_saas_portal() -> (
    tuple[str, list[RequirementItem], list[ConflictItem], list[InterpretationLabItem]]
):
    reqs = [
        RequirementItem(
            id="req-1",
            title="Brand assets & Vercel deployment preference",
            description="Client already has brand logo/colors and requested hosting on Vercel.",
            category="constraint",
            classification="Confirmed",
            resolution_status="confirmed_by_client",
            source_quote="We already have our brand logo and color palette ready, and we want it deployed on Vercel.",
            impact_level="Low",
        ),
        RequirementItem(
            id="req-2",
            title="Landing page with pricing and blog",
            description="Public marketing landing page including a pricing section and blog.",
            category="deliverable",
            classification="Confirmed",
            resolution_status="confirmed_by_client",
            source_quote="clean landing page with pricing, a blog",
            impact_level="Medium",
        ),
        RequirementItem(
            id="req-3",
            title="Aesthetic expectation: 'modern, premium website'",
            description="Subjective visual direction that could mean a clean template or bespoke motion/3D design.",
            category="deliverable",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="we need a modern, premium website for our B2B analytics startup",
            ambiguity_reason="'Modern, premium' is subjective and drives design effort, custom illustration, and animation scope.",
            conflict_with="req-7",
            impact_level="High",
            depends_on=["req-8"],
        ),
        RequirementItem(
            id="req-4",
            title="Client portal login & report viewing",
            description="Authenticated portal where users log in and view analytics reports; data source and auth method unspecified.",
            category="feature",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="a simple client portal where users can log in and view their reports",
            ambiguity_reason="Does not specify authentication method, user roles, or whether reports are live charts vs. downloadable PDFs.",
            impact_level="High",
            depends_on=["req-5"],
        ),
        RequirementItem(
            id="req-5",
            title="Undefined 'simple admin panel'",
            description="Team account management portal with unspecified permissions, CRUD actions, or audit needs.",
            category="feature",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="We also need a simple admin panel so our team can manage accounts.",
            ambiguity_reason="'Simple admin panel' can range from basic user invite/disable to full billing, role management, and report publishing.",
            conflict_with="req-7",
            impact_level="High",
        ),
        RequirementItem(
            id="req-6",
            title="Urgent timeline ('before our investor demo ASAP')",
            description="Hard urgency around an investor demo without an exact calendar date.",
            category="timeline",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="before our investor demo ASAP",
            ambiguity_reason="'ASAP' provides no target date and may conflict with building both a custom portal and admin panel.",
            conflict_with="req-3",
            impact_level="High",
        ),
        RequirementItem(
            id="req-7",
            title="Lightweight launch vs. multi-surface scope",
            description="Request asks to keep version 1 lightweight while listing marketing site, blog, client portal, and admin panel.",
            category="constraint",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="let's keep the initial version lightweight so we can launch quickly",
            ambiguity_reason="Tension between 'lightweight initial version' and four distinct product surfaces (landing, blog, portal, admin).",
            impact_level="High",
        ),
        RequirementItem(
            id="req-8",
            title="Target investor demo date",
            description="Exact calendar deadline for the investor demo is not provided.",
            category="timeline",
            classification="Missing",
            resolution_status="unconfirmed",
            source_quote=None,
            ambiguity_reason="Missing calendar date prevents realistic milestone planning.",
            impact_level="High",
        ),
        RequirementItem(
            id="req-9",
            title="Copywriting & blog content responsibility",
            description="No mention of who writes landing page copy, pricing tiers, or initial blog articles.",
            category="responsibility",
            classification="Missing",
            resolution_status="unconfirmed",
            source_quote=None,
            ambiguity_reason="Missing content ownership frequently delays marketing launches.",
            impact_level="Medium",
        ),
        RequirementItem(
            id="req-10",
            title="Budget ceiling & acceptance criteria",
            description="No budget range or definition of what constitutes investor-demo readiness.",
            category="budget",
            classification="Missing",
            resolution_status="unconfirmed",
            source_quote=None,
            ambiguity_reason="Cannot calibrate custom vs. phased scope without a budget boundary.",
            impact_level="High",
        ),
    ]

    conflicts = [
        ConflictItem(
            id="conf-1",
            title="Timeline vs. Scope Tension ('ASAP & lightweight' vs. 'premium + portal + admin')",
            description=(
                "The request asks for a 'modern, premium' site with a client portal, blog, and admin panel, "
                "while also requesting a 'lightweight' build 'before our investor demo ASAP'."
            ),
            item_ids=["req-3", "req-5", "req-6", "req-7"],
            quotes=[
                "before our investor demo ASAP",
                "let's keep the initial version lightweight so we can launch quickly",
            ],
            severity="Critical",
        )
    ]

    lab = [
        InterpretationLabItem(
            requirement_id="req-3",
            ambiguous_phrase="modern, premium website",
            source_quote="we need a modern, premium website for our B2B analytics startup",
            why_it_matters="Visual expectations strongly affect design hours, custom graphics, and interaction polish.",
            clarification_question="For the investor demo, is a refined design system with crisp typography sufficient, or are you expecting custom illustrations and motion design?",
            options=[
                InterpretationOption(
                    id="opt-3a",
                    label="Option A: Clean SaaS Design System",
                    meaning="Structured typography, polished spacing, brand palette, and responsive Tailwind components without bespoke illustrations.",
                    scope_impact="Fastest to ship; keeps focus on clarity and credibility for investors.",
                    timeline_effort="Low-to-moderate design effort",
                    assumptions=[
                        "Client supplies logo, colors, and final copy",
                        "Uses standard UI components and subtle transitions",
                    ],
                ),
                InterpretationOption(
                    id="opt-3b",
                    label="Option B: Bespoke Brand Showcase",
                    meaning="Custom product visuals/diagrams, interactive scroll choreography, and tailored visual storytelling.",
                    scope_impact="Adds dedicated UI/visual design sprint and custom asset creation.",
                    timeline_effort="Significantly higher design & frontend effort",
                    assumptions=[
                        "Requires visual reference alignment before build",
                        "May push back the investor demo date unless phased",
                    ],
                ),
            ],
        ),
        InterpretationLabItem(
            requirement_id="req-4",
            ambiguous_phrase="simple client portal where users can log in and view their reports",
            source_quote="a simple client portal where users can log in and view their reports",
            why_it_matters="Decides whether backend APIs, database permissions, and live charting are required in v1.",
            clarification_question="In version 1 of the client portal, should clients view static/uploaded PDF reports, or do they need live interactive analytics dashboards?",
            options=[
                InterpretationOption(
                    id="opt-4a",
                    label="Option A: Secure Document / Report Vault",
                    meaning="Email/password login where each client sees a list of uploaded PDF or summary reports.",
                    scope_impact="Minimal backend complexity; clean auth + per-account report access.",
                    timeline_effort="Lightweight v1 build",
                    assumptions=[
                        "Reports are generated externally and uploaded by your team",
                        "Single user role per client account",
                    ],
                ),
                InterpretationOption(
                    id="opt-4b",
                    label="Option B: Live Interactive Analytics Portal",
                    meaning="Authenticated dashboard pulling live metrics from a database or data warehouse with filters and charts.",
                    scope_impact="Requires data pipeline integration, API endpoints, and multi-tenant authorization.",
                    timeline_effort="Substantial full-stack engineering effort",
                    assumptions=[
                        "Data source / API already exists and is documented",
                        "Requires security & tenant isolation testing",
                    ],
                ),
            ],
        ),
        InterpretationLabItem(
            requirement_id="req-5",
            ambiguous_phrase="simple admin panel so our team can manage accounts",
            source_quote="We also need a simple admin panel so our team can manage accounts.",
            why_it_matters="Account management can be lightweight invite/toggle controls or a full multi-role operations console.",
            clarification_question="What exact actions does your team need in the admin panel on day one (e.g., invite/disable users, upload reports, or manage billing)?",
            options=[
                InterpretationOption(
                    id="opt-5a",
                    label="Option A: Basic Account & Report Upload Console",
                    meaning="Create/disable client logins and attach reports to a client account.",
                    scope_impact="Fits a lightweight v1 launch alongside the client portal.",
                    timeline_effort="Small incremental backend + UI effort",
                    assumptions=["Internal team shares one admin role"],
                ),
                InterpretationOption(
                    id="opt-5b",
                    label="Option B: Full Operations & Role Management Panel",
                    meaning="Multi-tier roles, usage analytics, audit logs, and subscription controls.",
                    scope_impact="Expands backend schema, authorization middleware, and admin UI.",
                    timeline_effort="Medium-to-high engineering effort; better suited for Phase 2",
                    assumptions=["Requires defined role matrix and billing provider"],
                ),
            ],
        ),
        InterpretationLabItem(
            requirement_id="req-6",
            ambiguous_phrase="before our investor demo ASAP",
            source_quote="before our investor demo ASAP",
            why_it_matters="Without a hard date and phased priority, 'ASAP' creates silent mismatch on launch readiness.",
            clarification_question="What exact date is your investor demo, and if time is tight, would you prefer launching the marketing site + clickable portal first?",
            options=[
                InterpretationOption(
                    id="opt-6a",
                    label="Option A: Phased Investor Demo Launch",
                    meaning="Ship marketing landing page + pricing + interactive demo portal first; defer full admin & blog to Phase 2.",
                    scope_impact="Protects demo deadline while keeping architecture ready for Phase 2.",
                    timeline_effort="Highest schedule certainty",
                    assumptions=["Investor demo needs polished storytelling and sample report flow"],
                ),
                InterpretationOption(
                    id="opt-6b",
                    label="Option B: Complete Production Release",
                    meaning="Ship public site, CMS blog, authenticated portal, and admin panel together before launch.",
                    scope_impact="Requires a longer calendar window and finalized copy upfront.",
                    timeline_effort="Longer pre-launch timeline",
                    assumptions=["All content, data schemas, and test accounts are ready"],
                ),
            ],
        ),
    ]

    return "B2B Analytics Startup Website & Client Portal", reqs, conflicts, lab


def _curated_bakery_ecommerce() -> (
    tuple[str, list[RequirementItem], list[ConflictItem], list[InterpretationLabItem]]
):
    reqs = [
        RequirementItem(
            id="req-1",
            title="Catalog size (~25 seasonal items)",
            description="Online store catalog scoped around approximately 25 seasonal bakery products.",
            category="deliverable",
            classification="Confirmed",
            resolution_status="confirmed_by_client",
            source_quote="online store for around 25 seasonal items",
            impact_level="Low",
        ),
        RequirementItem(
            id="req-2",
            title="Payment methods: UPI and credit cards",
            description="Checkout must support UPI and credit card payments.",
            category="feature",
            classification="Confirmed",
            resolution_status="confirmed_by_client",
            source_quote="pay with UPI and credit cards",
            impact_level="Medium",
        ),
        RequirementItem(
            id="req-3",
            title="In-store pickup fulfillment",
            description="Customers can pick up orders directly from the bakery.",
            category="feature",
            classification="Confirmed",
            resolution_status="confirmed_by_client",
            source_quote="pick up orders from our shop",
            impact_level="Low",
        ),
        RequirementItem(
            id="req-4",
            title="Luxury aesthetic vs. 'super basic and affordable'",
            description="Requests both a 'high-end like big luxury bakeries' feel and a 'super basic and affordable' build.",
            category="deliverable",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="feel warm and high-end like big luxury bakeries",
            ambiguity_reason="Luxury visual polish vs. basic/affordable budget requires aligning on template vs. bespoke design.",
            conflict_with="req-6",
            impact_level="High",
        ),
        RequirementItem(
            id="req-5",
            title="Custom cake ordering with live scheduling",
            description="Interactive cake customization + live calendar/slot booking.",
            category="feature",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="custom cake ordering with live scheduling",
            ambiguity_reason="Can mean a structured inquiry form with pickup date picker OR full real-time kitchen capacity & pricing configurator.",
            conflict_with="req-6",
            impact_level="High",
            depends_on=["req-8"],
        ),
        RequirementItem(
            id="req-6",
            title="2-week launch timeline & photo dependency",
            description="Targets a 2-week build while stating product photos will only arrive 'once everything is built'.",
            category="timeline",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="need it ready in 2 weeks",
            ambiguity_reason="Two weeks is tight for custom cake scheduling + payment onboarding, and delayed photos block visual QA.",
            impact_level="High",
        ),
        RequirementItem(
            id="req-7",
            title="Photo delivery timing ('after everything is built')",
            description="Product photography is deferred until after build completion.",
            category="responsibility",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="We will send photos later once everything is built.",
            ambiguity_reason="Luxury bakery look depends heavily on real photography; placeholder images risk visual rework later.",
            impact_level="Medium",
        ),
        RequirementItem(
            id="req-8",
            title="Delivery vs. pickup-only scope",
            description="Mentions shop pickup, but does not state whether local delivery, shipping, or delivery zones are needed.",
            category="feature",
            classification="Missing",
            resolution_status="unconfirmed",
            source_quote=None,
            ambiguity_reason="Missing fulfillment boundary affects checkout, tax/delivery fee calculation, and address validation.",
            impact_level="High",
        ),
        RequirementItem(
            id="req-9",
            title="Payment gateway account & KYC ownership",
            description="No mention of existing Razorpay/Stripe/PayU merchant account for UPI & cards.",
            category="responsibility",
            classification="Missing",
            resolution_status="unconfirmed",
            source_quote=None,
            ambiguity_reason="Merchant KYC approval can take several days and impact a 2-week launch target.",
            impact_level="High",
        ),
    ]

    conflicts = [
        ConflictItem(
            id="conf-1",
            title="Scope & Timeline vs. 'Super Basic and Affordable' Constraint",
            description=(
                "The request asks for a 'high-end like big luxury bakeries' store with 'custom cake ordering with live scheduling' "
                "in 2 weeks, while also asking to 'keep things super basic and affordable'."
            ),
            item_ids=["req-4", "req-5", "req-6"],
            quotes=[
                "feel warm and high-end like big luxury bakeries, and I need it ready in 2 weeks",
                "custom cake ordering with live scheduling, though we want to keep things super basic and affordable",
            ],
            severity="Critical",
        )
    ]

    lab = [
        InterpretationLabItem(
            requirement_id="req-5",
            ambiguous_phrase="custom cake ordering with live scheduling",
            source_quote="custom cake ordering with live scheduling",
            why_it_matters="A real-time capacity configurator adds major complexity compared to a guided request form.",
            clarification_question="For custom cakes, do customers need instant dynamic pricing and real-time kitchen slot blocking, or a guided custom-order form with pickup date selection?",
            options=[
                InterpretationOption(
                    id="opt-b5a",
                    label="Option A: Guided Cake Request + Pickup Date Picker",
                    meaning="Customers choose flavor, size, message, and preferred pickup date with blocked blackout days; bakery confirms final quote.",
                    scope_impact="Fits comfortably inside an affordable 2-week storefront build.",
                    timeline_effort="Low complexity",
                    assumptions=["Bakery manually confirms custom cake capacity"],
                ),
                InterpretationOption(
                    id="opt-b5b",
                    label="Option B: Real-Time Configurator & Live Kitchen Capacity",
                    meaning="Dynamic pricing matrix per tier/filling plus automated daily slot limits and instant checkout.",
                    scope_impact="Requires custom pricing rules engine and inventory-per-day scheduling logic.",
                    timeline_effort="High complexity; challenges a 2-week budget build",
                    assumptions=["Defined pricing matrix and daily production rules"],
                ),
            ],
        ),
        InterpretationLabItem(
            requirement_id="req-4",
            ambiguous_phrase="warm and high-end like big luxury bakeries",
            source_quote="feel warm and high-end like big luxury bakeries",
            why_it_matters="Visual polish on an affordable build comes from typography & layout discipline rather than custom animations.",
            clarification_question="If we use a clean editorial storefront template tuned with warm colors and serif typography, does that match the luxury feel you want within budget?",
            options=[
                InterpretationOption(
                    id="opt-b4a",
                    label="Option A: Curated Editorial Storefront Theme",
                    meaning="Warm palette, refined typography, and generous whitespace using a proven storefront layout.",
                    scope_impact="Balances luxury feel with affordable timeline.",
                    timeline_effort="Low-to-moderate effort",
                    assumptions=["High-resolution photography is supplied cleanly"],
                ),
                InterpretationOption(
                    id="opt-b4b",
                    label="Option B: Custom Branded Flagship Experience",
                    meaning="Bespoke page transitions, custom packaging illustrations, and tailored storytelling sections.",
                    scope_impact="Increases design/frontend hours beyond a basic affordable store.",
                    timeline_effort="High design & engineering effort",
                    assumptions=["Expanded timeline and dedicated art direction"],
                ),
            ],
        ),
    ]

    return "Artisan Bakery Online Storefront", reqs, conflicts, lab


def _curated_fitness_mvp() -> (
    tuple[str, list[RequirementItem], list[ConflictItem], list[InterpretationLabItem]]
):
    reqs = [
        RequirementItem(
            id="req-1",
            title="Coach video uploads & direct client messaging",
            description="Two-sided workflow allowing coaches to upload workout videos and message clients directly.",
            category="feature",
            classification="Confirmed",
            resolution_status="confirmed_by_client",
            source_quote="Coaches should be able to upload workout videos and message clients directly.",
            impact_level="Medium",
        ),
        RequirementItem(
            id="req-2",
            title="Client daily check-ins & progress tracking",
            description="Clients can submit daily check-ins and view progress history.",
            category="feature",
            classification="Confirmed",
            resolution_status="confirmed_by_client",
            source_quote="Clients need daily check-ins, progress tracking",
            impact_level="Medium",
        ),
        RequirementItem(
            id="req-3",
            title="Unspecified 'app MVP' platform (Web vs. iOS/Android)",
            description="Says 'app MVP' without specifying responsive web app (PWA) vs. native iOS/Android stores.",
            category="constraint",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="need an app MVP",
            ambiguity_reason="Native iOS/Android doubles platform complexity and App Store review time compared to a mobile-first web app.",
            impact_level="High",
            depends_on=["req-6"],
        ),
        RequirementItem(
            id="req-4",
            title="Ambiguous 'smart workout recommendations'",
            description="Could mean rule-based tags by coach, or an AI/ML personalization engine.",
            category="feature",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="smart workout recommendations",
            ambiguity_reason="Rule-based filtering vs. adaptive ML recommendations has vastly different data, safety, and engineering scope.",
            impact_level="High",
        ),
        RequirementItem(
            id="req-5",
            title="Unspecified 'existing calendar tool' integration",
            description="Requests integration with an unnamed calendar tool.",
            category="constraint",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="integrate with our existing calendar tool",
            ambiguity_reason="Google Calendar / Calendly embeds are straightforward; proprietary or two-way sync tools require API investigation.",
            impact_level="Medium",
        ),
        RequirementItem(
            id="req-6",
            title="Broad timeline ('Launch target is Q2')",
            description="Targets Q2 without specifying early vs. late Q2 or beta testing window.",
            category="timeline",
            classification="Unclear",
            resolution_status="unconfirmed",
            source_quote="Launch target is Q2",
            ambiguity_reason="Needs exact target month and whether app store review buffers are included.",
            impact_level="Medium",
        ),
        RequirementItem(
            id="req-7",
            title="Video hosting & storage limits",
            description="No mention of video length, storage provider (Mux/Cloudflare/S3), or bandwidth expectations.",
            category="constraint",
            classification="Missing",
            resolution_status="unconfirmed",
            source_quote=None,
            ambiguity_reason="Video streaming infrastructure is a core recurring cost and architecture decision.",
            impact_level="High",
        ),
        RequirementItem(
            id="req-8",
            title="Initial workout content & onboarding copy",
            description="No confirmation on whether coaches already have videos ready for launch testing.",
            category="responsibility",
            classification="Missing",
            resolution_status="unconfirmed",
            source_quote=None,
            ambiguity_reason="Needed for realistic QA before onboarding paying clients.",
            impact_level="Low",
        ),
    ]

    conflicts: list[ConflictItem] = []

    lab = [
        InterpretationLabItem(
            requirement_id="req-3",
            ambiguous_phrase="app MVP",
            source_quote="need an app MVP",
            why_it_matters="Target platform choice determines tech stack, cost, and launch speed.",
            clarification_question="For this Q2 MVP, do you need downloadable iOS/Android apps in the app stores, or would a mobile-first web app (installable PWA) work for your initial cohort?",
            options=[
                InterpretationOption(
                    id="opt-f3a",
                    label="Option A: Mobile-First Web App (PWA)",
                    meaning="Responsive web application optimized for phone browsers with home-screen install and instant updates.",
                    scope_impact="Single codebase; avoids App Store / Play Store approval delays.",
                    timeline_effort="Fastest path to Q2 MVP launch",
                    assumptions=["Push notifications optional or handled via email/SMS"],
                ),
                InterpretationOption(
                    id="opt-f3b",
                    label="Option B: Cross-Platform Native Mobile Apps",
                    meaning="React Native / Flutter apps published to Apple App Store and Google Play.",
                    scope_impact="Requires store developer accounts, review compliance, and native video/upload handling.",
                    timeline_effort="Higher QA and release overhead",
                    assumptions=["Apple/Google developer accounts available early"],
                ),
            ],
        ),
        InterpretationLabItem(
            requirement_id="req-4",
            ambiguous_phrase="smart workout recommendations",
            source_quote="smart workout recommendations",
            why_it_matters="Separates safe, predictable rule-based matching from complex automated fitness recommendations.",
            clarification_question="By 'smart workout recommendations', do you want rule-based suggestions using coach-assigned goals/tags, or automated AI-generated workout plans?",
            options=[
                InterpretationOption(
                    id="opt-f4a",
                    label="Option A: Goal & Tag-Based Workout Matching",
                    meaning="Suggests coach-approved workouts matching a client's selected goal, fitness level, and available time.",
                    scope_impact="Predictable, coach-safe, and fast to implement in an MVP.",
                    timeline_effort="Low-to-moderate effort",
                    assumptions=["Coaches tag uploaded videos by goal and difficulty"],
                ),
                InterpretationOption(
                    id="opt-f4b",
                    label="Option B: Adaptive AI Recommendation Engine",
                    meaning="Dynamically adjusts workout plans based on check-in history and fatigue trends.",
                    scope_impact="Requires recommendation logic, safety guardrails, and longitudinal data.",
                    timeline_effort="High complexity; recommended for post-MVP",
                    assumptions=["Clear clinical/safety review boundaries defined"],
                ),
            ],
        ),
    ]

    return "Fitness Coaching MVP Application", reqs, conflicts, lab


# ---------------------------------------------------------------------------
# General Heuristic Demo Analyzer (for ANY custom pasted client text)
# ---------------------------------------------------------------------------

VAGUE_TRIGGERS: list[tuple[str, str, str, list[tuple[str, str, str, str]]]] = [
    (
        r"\b(modern|premium|high-end|sleek|luxury|polished|clean|high quality|user-friendly|intuitive)\b",
        "Subjective visual or UX expectation",
        "Subjective quality terms mean different things across stakeholders and directly drive design and polish hours.",
        [
            (
                "Option A: Clean Design System",
                "Structured typography, cohesive palette, and responsive standard components without custom 3D or bespoke artwork.",
                "Predictable UI deliverable using proven layout patterns; fast to ship.",
                "Low-to-moderate design effort",
            ),
            (
                "Option B: Bespoke Brand Experience",
                "Custom illustrations, tailored visual storytelling, micro-interactions, and dedicated UX polish iterations.",
                "Expands deliverable to include custom art direction and bespoke frontend motion.",
                "High design & frontend effort",
            ),
        ],
    ),
    (
        r"\b(simple|basic|lightweight|minimal|easy|mvp)\b",
        "Undefined simplicity / MVP boundary",
        "'Simple' or 'MVP' often hides multi-step workflows (auth, permissions, edge cases) that still require engineering.",
        [
            (
                "Option A: Essential Core Flow Only",
                "Minimum viable screens with single user role and lightweight/manual operational handling.",
                "Delivers one core workflow with tight scope and fewer failure paths.",
                "Lightweight v1 scope",
            ),
            (
                "Option B: Full Self-Serve Workflow",
                "Includes automated onboarding, validation rules, error recovery, and self-service management.",
                "Delivers a production-hardened self-serve workflow with extra backend & QA states.",
                "Moderate-to-high scope",
            ),
        ],
    ),
    (
        r"\b(asap|soon|quickly|urgent|rush|fast)\b",
        "Unanchored urgency or performance expectation",
        "Urgency words without a calendar date create unspoken expectations about turnaround, scope cuts, or latency targets.",
        [
            (
                "Option A: Phased Rapid Release",
                "Deliver core must-have workflow first by an agreed target date; schedule secondary features in Phase 2.",
                "Delivers a focused Phase 1 milestone with high schedule certainty.",
                "High schedule predictability",
            ),
            (
                "Option B: Full-Scope Single Launch",
                "Wait to release until every requested capability is completed and tested together.",
                "Delivers the full requested surface area in one release with a longer calendar window.",
                "Longer lead time",
            ),
        ],
    ),
    (
        r"\b(smart|ai|intelligent|automated|seamless|scalable|robust|flexible)\b",
        "Unspecified intelligence or automation depth",
        "Terms like 'smart' or 'automated' could mean deterministic rule-based logic or adaptive AI/integration pipelines.",
        [
            (
                "Option A: Deterministic Rules & Templates",
                "Predictable rule-based logic or structured automation triggered by explicit user actions.",
                "Delivers transparent, testable rules with zero external model latency or hallucination risk.",
                "Low-to-moderate engineering effort",
            ),
            (
                "Option B: Adaptive AI / Deep Integration",
                "LLM or ML-driven behavior with prompt/validation guardrails and external API orchestration.",
                "Delivers AI-assisted capabilities plus evaluation, fallback handling, and API cost planning.",
                "Higher engineering & QA effort",
            ),
        ],
    ),
    (
        r"\b(admin panel|dashboard|portal|analytics|reports|cms)\b",
        "Broad feature term with unspecified roles & actions",
        "Dashboard/portal requests vary widely based on user roles, live data vs. static exports, and CRUD permissions.",
        [
            (
                "Option A: Focused Read & Essential Actions",
                "Single-role view with core summary metrics or uploaded documents and basic filtering.",
                "Delivers a focused single-role view without multi-tenant permission matrices.",
                "Moderate effort",
            ),
            (
                "Option B: Multi-Role Interactive Console",
                "Role-based access control, real-time filtering, CRUD workflows, and export/audit features.",
                "Delivers a full multi-role console with authorization middleware and audit history.",
                "High full-stack effort",
            ),
        ],
    ),
    (
        r"\b(integrate|integration|sync|connect with|api|third[- ]party|etc\.?|similar to)\b",
        "Open-ended integration or reference scope",
        "Open-ended integration phrases or 'etc.' leave external APIs, data direction, and error handling unspecified.",
        [
            (
                "Option A: One-Way Webhook / Link Integration",
                "Outbound link, embed, or simple one-way event push to a single named external tool.",
                "Delivers basic connectivity with minimal external API maintenance.",
                "Low-to-moderate effort",
            ),
            (
                "Option B: Two-Way Real-Time Sync",
                "Bi-directional API synchronization with auth tokens, conflict resolution, and retry queues.",
                "Delivers full two-way sync requiring external API documentation and failure recovery.",
                "High backend & QA effort",
            ),
        ],
    ),
]


_PROJECT_SIGNAL_RE = re.compile(
    r"\b(website|web|app|portal|dashboard|store|shop|e-commerce|ecommerce|landing|page|feature|"
    r"build|create|need|want|develop|design|client|user|admin|login|auth|payment|checkout|"
    r"api|database|mobile|ios|android|blog|pricing|report|booking|calendar|mvp|software|system)\b",
    re.IGNORECASE,
)


def _heuristic_analyze(
    text: str,
) -> tuple[str, list[RequirementItem], list[ConflictItem], list[InterpretationLabItem], Optional[str]]:
    raw_sentences = [
        s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()
    ]
    if not raw_sentences:
        raw_sentences = [text]

    # Deduplicate repeated identical sentences (ignoring case/whitespace)
    sentences: list[str] = []
    seen_norm: set[str] = set()
    for sent in raw_sentences:
        norm = re.sub(r"\s+", " ", sent).strip().lower()
        if norm and norm not in seen_norm:
            seen_norm.add(norm)
            sentences.append(sent)

    signal_matches = len(_PROJECT_SIGNAL_RE.findall(text))
    low_signal_warning: Optional[str] = None
    if signal_matches == 0 or len(re.findall(r"[a-zA-Z]{3,}", text)) < 3:
        low_signal_warning = (
            "This input contains few or no concrete software/project requirements. "
            "No deliverables were fabricated—review the Missing essentials below or paste a more detailed client message."
        )

    reqs: list[RequirementItem] = []
    lab: list[InterpretationLabItem] = []
    conflicts: list[ConflictItem] = []

    unclear_ids: list[str] = []
    seen_trigger_keys: set[str] = set()
    has_urgency = bool(re.search(r"\b(asap|soon|urgent|2 weeks|next week|quickly|fast)\b", text, re.I))
    has_heavy_scope = bool(
        re.search(r"\b(portal|admin|dashboard|e-commerce|payment|ai|smart|custom|mobile app)\b", text, re.I)
    )
    has_budget_tight = bool(re.search(r"\b(affordable|cheap|basic|lightweight|budget|minimal)\b", text, re.I))

    req_counter = 1
    if not low_signal_warning:
        for sent in sentences[:12]:
            cat = _infer_category(sent)
            matched_in_sentence: list[tuple[str, str, str, list[tuple[str, str, str, str]]]] = []

            for pattern, reason_title, why_matters, opts in VAGUE_TRIGGERS:
                m = re.search(pattern, sent, re.IGNORECASE)
                if m:
                    phrase = m.group(0)
                    dedupe_key = f"{reason_title}:{phrase.lower()}"
                    if dedupe_key not in seen_trigger_keys:
                        seen_trigger_keys.add(dedupe_key)
                        matched_in_sentence.append((phrase, reason_title, why_matters, opts))

            if matched_in_sentence:
                # Create an Unclear requirement & Interpretation Lab entry per distinct ambiguity found
                for matched_phrase, reason_title, why_matters, opts in matched_in_sentence[:2]:
                    req_id = f"req-{req_counter}"
                    req_counter += 1
                    reqs.append(
                        RequirementItem(
                            id=req_id,
                            title=f"{reason_title}: '{matched_phrase}'",
                            description=sent,
                            category=cat,
                            classification="Unclear",
                            resolution_status="unconfirmed",
                            source_quote=sent,
                            ambiguity_reason=why_matters,
                            impact_level="High",
                        )
                    )
                    unclear_ids.append(req_id)

                    lab_opts = [
                        InterpretationOption(
                            id=f"opt-{req_counter}-{o_idx}",
                            label=o_label,
                            meaning=o_meaning,
                            scope_impact=o_scope,
                            deliverable_delta=o_scope,
                            timeline_effort=o_effort,
                            assumptions=["Requires client sign-off before development begins"],
                        )
                        for o_idx, (o_label, o_meaning, o_scope, o_effort) in enumerate(opts, start=1)
                    ]
                    lab.append(
                        InterpretationLabItem(
                            requirement_id=req_id,
                            ambiguous_phrase=matched_phrase or sent[:45],
                            source_quote=sent,
                            why_it_matters=why_matters,
                            clarification_question=(
                                f"Regarding \"{matched_phrase}\", which option best matches your intent for version 1?"
                            ),
                            options=lab_opts,
                        )
                    )
            else:
                # Only treat as Confirmed if sentence has meaningful length & project signal
                if len(sent.split()) >= 3 and _PROJECT_SIGNAL_RE.search(sent):
                    req_id = f"req-{req_counter}"
                    req_counter += 1
                    reqs.append(
                        RequirementItem(
                            id=req_id,
                            title=_summarize_sentence(sent),
                            description=sent,
                            category=cat,
                            classification="Confirmed",
                            resolution_status="confirmed_by_client",
                            source_quote=sent,
                            impact_level="Medium",
                        )
                    )
                elif len(sent.split()) >= 2:
                    req_id = f"req-{req_counter}"
                    req_counter += 1
                    reqs.append(
                        RequirementItem(
                            id=req_id,
                            title=f"Unstructured note: {_summarize_sentence(sent)}",
                            description=sent,
                            category="other",
                            classification="Unclear",
                            resolution_status="unconfirmed",
                            source_quote=sent,
                            ambiguity_reason="Statement lacks specific deliverable, feature, or acceptance detail.",
                            impact_level="Medium",
                        )
                    )

    # Check common missing project essentials
    missing_checks = [
        (
            r"\b(\d{1,2}[/-]\d{1,2}|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|q[1-4]|weeks?|months?|friday|monday)\b",
            "Target launch date & milestones",
            "timeline",
            "No concrete calendar deadline or milestone schedule is stated in the request.",
            "High",
        ),
        (
            r"\b(\$|usd|inr|eur|budget|cost|price|affordable)\b",
            "Budget range or phase-1 ceiling",
            "budget",
            "No budget range or cost constraint is mentioned to calibrate scope trade-offs.",
            "High",
        ),
        (
            r"\b(copy|content|photos|images|logo|brand|assets|text)\b",
            "Content, copy & brand asset ownership",
            "responsibility",
            "Request does not clarify who supplies final copy, imagery, and branding assets.",
            "Medium",
        ),
        (
            r"\b(acceptance|criteria|success|done|sign-off|testing|qa)\b",
            "Acceptance criteria & sign-off definition",
            "deliverable",
            "No objective criteria define when deliverables are considered complete and approved.",
            "Medium",
        ),
    ]

    next_idx = req_counter
    for pattern, title, cat, reason, impact in missing_checks:
        if not re.search(pattern, text, re.IGNORECASE):
            reqs.append(
                RequirementItem(
                    id=f"req-{next_idx}",
                    title=title,
                    description=reason,
                    category=cat,  # type: ignore[arg-type]
                    classification="Missing",
                    resolution_status="unconfirmed",
                    source_quote=None,
                    ambiguity_reason=reason,
                    impact_level=impact,  # type: ignore[arg-type]
                )
            )
            next_idx += 1

    if (has_urgency or has_budget_tight) and has_heavy_scope and len(unclear_ids) >= 1:
        conflicts.append(
            ConflictItem(
                id="conf-1",
                title="Scope Ambition vs. Speed / Lightweight Constraint",
                description=(
                    "The request combines multi-feature scope expectations with urgency or lightweight/affordable constraints. "
                    "Confirming phase-1 priorities will prevent hidden delivery risk."
                ),
                item_ids=unclear_ids[:3],
                quotes=[r.source_quote for r in reqs if r.id in unclear_ids[:2] and r.source_quote],
                severity="High",
            )
        )

    title_guess = _guess_title(text)
    return title_guess, reqs, conflicts, lab, low_signal_warning


def _infer_category(sentence: str) -> str:
    s = sentence.lower()
    if any(w in s for w in ["deadline", "asap", "week", "month", "launch", "q1", "q2", "q3", "q4", "date"]):
        return "timeline"
    if any(w in s for w in ["budget", "price", "cost", "affordable", "$"]):
        return "budget"
    if any(w in s for w in ["we will", "our team", "logo", "photos", "copy", "content"]):
        return "responsibility"
    if any(w in s for w in ["vercel", "aws", "mobile", "react", "hosted", "integrate", "platform", "fast"]):
        return "constraint"
    if any(w in s for w in ["website", "app", "store", "landing page", "mvp"]):
        return "deliverable"
    return "feature"


def _summarize_sentence(sentence: str) -> str:
    words = sentence.strip().rstrip(".!?").split()
    snippet = " ".join(words[:9])
    if len(words) > 9:
        snippet += "..."
    return snippet


def _guess_title(text: str) -> str:
    lower = text.lower()
    if "bakery" in lower or "store" in lower or "e-commerce" in lower:
        return "E-Commerce Storefront Brief"
    if "portal" in lower or "saas" in lower or "dashboard" in lower:
        return "Web Platform & Portal Brief"
    if "mobile" in lower or "app" in lower:
        return "Application MVP Brief"
    return "Client Project Scope Brief"
