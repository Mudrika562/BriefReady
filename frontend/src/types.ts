export type ClassificationType = 'Confirmed' | 'Unclear' | 'Missing';

export type ResolutionStatus =
  | 'confirmed_by_client'
  | 'awaiting_confirmation'
  | 'not_applicable'
  | 'unconfirmed';

export type RequirementCategory =
  | 'deliverable'
  | 'feature'
  | 'constraint'
  | 'timeline'
  | 'responsibility'
  | 'budget'
  | 'other';

export type ImpactLevel = 'High' | 'Medium' | 'Low';
export type SeverityLevel = 'Critical' | 'High' | 'Medium' | 'Low';

export interface RequirementItem {
  id: string;
  title: string;
  description: string;
  category: RequirementCategory;
  classification: ClassificationType;
  resolution_status: ResolutionStatus;
  source_quote: string | null;
  quote_verified: boolean;
  verification_note?: string | null;
  ambiguity_reason?: string | null;
  conflict_with?: string | null;
  is_ai_suggestion: boolean;
  depends_on: string[];
  impact_level: ImpactLevel;
  user_edited_text?: string | null;
  confirmed_meaning?: string | null;
}

export interface ConflictItem {
  id: string;
  title: string;
  description: string;
  item_ids: string[];
  quotes: string[];
  severity: SeverityLevel;
}

export interface InterpretationOption {
  id: string;
  label: string;
  meaning: string;
  scope_impact: string;
  deliverable_delta?: string;
  timeline_effort: string;
  assumptions: string[];
  is_confirmed: false;
}

export interface InterpretationLabItem {
  requirement_id: string;
  ambiguous_phrase: string;
  source_quote: string | null;
  quote_verified: boolean;
  why_it_matters: string;
  deliverable_difference?: string;
  options: InterpretationOption[];
  clarification_question: string;
  selected_option_id: string | null;
}

export interface RiskScoreFactor {
  label: string;
  points: number;
  detail: string;
}

export interface RiskRadarItem {
  id: string;
  requirement_id: string;
  title: string;
  classification?: ClassificationType;
  source_quote?: string | null;
  risk_score: number;
  severity: SeverityLevel;
  impact_area: string;
  consequence?: string;
  dependency_count: number;
  blocked_items: string[];
  score_factors?: RiskScoreFactor[];
  rationale: string;
}

export interface ClarificationQuestion {
  id: string;
  requirement_id: string;
  priority_rank: number;
  risk_score: number;
  severity: SeverityLevel;
  question: string;
  why_asking: string;
  related_phrase: string | null;
  included_in_export: boolean;
}

export interface SummaryStats {
  total_items: number;
  confirmed_count: number;
  unclear_count: number;
  missing_count: number;
  conflict_count: number;
  verified_quote_rate: number;
}

export interface ValidationReport {
  stages_executed: string[];
  quotes_checked: number;
  quotes_verified: number;
  quotes_downgraded: number;
  missing_quotes_stripped: number;
  safeguards_applied: string[];
}

export interface AnalyzeResponse {
  analysis_id: string;
  mode: 'demo' | 'gemini' | 'openai';
  model_used: string;
  fallback_triggered?: boolean;
  fallback_reason?: string | null;
  low_signal_warning?: string | null;
  original_text: string;
  project_title_suggestion: string;
  summary_stats: SummaryStats;
  requirements: RequirementItem[];
  conflicts: ConflictItem[];
  interpretation_lab: InterpretationLabItem[];
  risk_radar: RiskRadarItem[];
  clarification_questions: ClarificationQuestion[];
  validation_report: ValidationReport;
  responsible_ai_notice: string;
}

export interface ChecklistItem {
  id: string;
  title: string;
  category: string;
  status: 'Confirmed' | 'To be confirmed' | 'Not applicable';
  detail: string;
  source_quote: string | null;
}

export interface BriefResponse {
  project_title: string;
  confirmed_summary: string[];
  confirmed_deliverables: ChecklistItem[];
  constraints_and_timeline: string[];
  responsibilities: string[];
  to_be_confirmed: string[];
  not_applicable_items: string[];
  custom_notes: string;
  markdown_export: string;
}

export type ScopeChangeStatus = 'Added' | 'Modified' | 'Conflict' | 'Existing';
export type BaselineMatchStatus = 'Confirmed' | 'To be confirmed' | 'Not in baseline';
export type ScopeReviewDecision = 'Pending Review' | 'Keep Separate (Phase 2)' | 'Accept Manually' | 'Push Back';

export interface ScopeChangeItem {
  id: string;
  title: string;
  status: ScopeChangeStatus;
  source_quote: string | null;
  quote_verified: boolean;
  related_baseline_title: string | null;
  baseline_evidence?: string | null;
  baseline_status?: BaselineMatchStatus;
  explanation: string;
  impact_summary?: string;
  recommended_action: string;
  auto_approved: false;
}

export interface ScopeCompareResponse {
  mode: 'demo' | 'gemini' | 'openai';
  fallback_triggered?: boolean;
  fallback_reason?: string | null;
  follow_up_message: string;
  changes: ScopeChangeItem[];
  summary: Record<string, number>;
  safeguard_notice?: string;
}

export interface SampleRequestItem {
  id: string;
  title: string;
  tag: string;
  summary: string;
  request_text: string;
  follow_up_example: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  active_provider: 'demo' | 'gemini' | 'openai';
  model: string;
  demo_mode_available: boolean;
  live_ai_configured: boolean;
}
