from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


ClassificationType = Literal["Confirmed", "Unclear", "Missing"]
ResolutionStatus = Literal[
    "confirmed_by_client",
    "awaiting_confirmation",
    "not_applicable",
    "unconfirmed",
]
RequirementCategory = Literal[
    "deliverable",
    "feature",
    "constraint",
    "timeline",
    "responsibility",
    "budget",
    "other",
]
ImpactLevel = Literal["High", "Medium", "Low"]
SeverityLevel = Literal["Critical", "High", "Medium", "Low"]


class RequirementItem(BaseModel):
    id: str
    title: str
    description: str
    category: RequirementCategory = "feature"
    classification: ClassificationType
    resolution_status: ResolutionStatus = "unconfirmed"
    source_quote: Optional[str] = None
    quote_verified: bool = False
    verification_note: Optional[str] = None
    ambiguity_reason: Optional[str] = None
    conflict_with: Optional[str] = None
    is_ai_suggestion: bool = False
    depends_on: list[str] = Field(default_factory=list)
    impact_level: ImpactLevel = "Medium"
    user_edited_text: Optional[str] = None
    confirmed_meaning: Optional[str] = None


class ConflictItem(BaseModel):
    id: str
    title: str
    description: str
    item_ids: list[str] = Field(default_factory=list)
    quotes: list[str] = Field(default_factory=list)
    severity: SeverityLevel = "High"


class InterpretationOption(BaseModel):
    id: str
    label: str
    meaning: str
    scope_impact: str
    timeline_effort: str
    assumptions: list[str] = Field(default_factory=list)
    # Responsible AI guardrail: AI-generated options are always unconfirmed possibilities.
    is_confirmed: Literal[False] = False


class InterpretationLabItem(BaseModel):
    requirement_id: str
    ambiguous_phrase: str
    source_quote: Optional[str] = None
    quote_verified: bool = False
    why_it_matters: str
    options: list[InterpretationOption] = Field(default_factory=list)
    clarification_question: str
    selected_option_id: Optional[str] = None


class RiskRadarItem(BaseModel):
    id: str
    requirement_id: str
    title: str
    risk_score: int = Field(ge=1, le=100)
    severity: SeverityLevel
    impact_area: str
    dependency_count: int = 0
    blocked_items: list[str] = Field(default_factory=list)
    rationale: str


class ClarificationQuestion(BaseModel):
    id: str
    requirement_id: str
    priority_rank: int
    risk_score: int
    severity: SeverityLevel
    question: str
    why_asking: str
    related_phrase: Optional[str] = None
    included_in_export: bool = True


class SummaryStats(BaseModel):
    total_items: int
    confirmed_count: int
    unclear_count: int
    missing_count: int
    conflict_count: int
    verified_quote_rate: float


class ValidationReport(BaseModel):
    stages_executed: list[str]
    quotes_checked: int
    quotes_verified: int
    quotes_downgraded: int
    missing_quotes_stripped: int
    safeguards_applied: list[str]


class AnalyzeRequest(BaseModel):
    request_text: str = Field(..., min_length=15, max_length=15000)
    use_demo: bool = False
    sample_id: Optional[str] = None


class AnalyzeResponse(BaseModel):
    analysis_id: str
    mode: Literal["demo", "gemini", "openai"]
    model_used: str
    original_text: str
    project_title_suggestion: str
    summary_stats: SummaryStats
    requirements: list[RequirementItem]
    conflicts: list[ConflictItem]
    interpretation_lab: list[InterpretationLabItem]
    risk_radar: list[RiskRadarItem]
    clarification_questions: list[ClarificationQuestion]
    validation_report: ValidationReport
    responsible_ai_notice: str


class BriefGenerateRequest(BaseModel):
    project_title: str = Field(..., min_length=1, max_length=200)
    client_name: str = "Client"
    prepared_by: str = "Builder / Team"
    original_text: str
    requirements: list[RequirementItem]
    interpretation_lab: list[InterpretationLabItem] = Field(default_factory=list)
    custom_notes: str = ""


class ChecklistItem(BaseModel):
    id: str
    title: str
    category: str
    status: Literal["Confirmed", "To be confirmed", "Not applicable"]
    detail: str
    source_quote: Optional[str] = None


class BriefResponse(BaseModel):
    project_title: str
    confirmed_summary: list[str]
    confirmed_deliverables: list[ChecklistItem]
    constraints_and_timeline: list[str]
    responsibilities: list[str]
    to_be_confirmed: list[str]
    not_applicable_items: list[str]
    custom_notes: str
    markdown_export: str


class ScopeCompareRequest(BaseModel):
    baseline_requirements: list[RequirementItem]
    follow_up_message: str = Field(..., min_length=10, max_length=10000)
    use_demo: bool = False


ScopeChangeStatus = Literal["Added", "Modified", "Conflict", "Existing"]


class ScopeChangeItem(BaseModel):
    id: str
    title: str
    status: ScopeChangeStatus
    source_quote: Optional[str] = None
    quote_verified: bool = False
    related_baseline_title: Optional[str] = None
    explanation: str
    recommended_action: str


class ScopeCompareResponse(BaseModel):
    mode: Literal["demo", "gemini", "openai"]
    follow_up_message: str
    changes: list[ScopeChangeItem]
    summary: dict[str, int]


class SampleRequestItem(BaseModel):
    id: str
    title: str
    tag: str
    summary: str
    request_text: str
    follow_up_example: str
