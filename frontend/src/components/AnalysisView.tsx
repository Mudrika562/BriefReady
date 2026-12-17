import { useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Edit3,
  FlaskConical,
  HelpCircle,
  Info,
  Quote,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import type {
  AnalyzeResponse,
  ClassificationType,
  RequirementItem,
  ResolutionStatus,
} from '../types';

interface AnalysisViewProps {
  analysis: AnalyzeResponse;
  requirements: RequirementItem[];
  onUpdateRequirement: (id: string, patch: Partial<RequirementItem>) => void;
  onHighlightQuote: (quote: string | null) => void;
  onOpenLabForRequirement: (reqId: string) => void;
  onGoToQuestions: () => void;
}

const CLASSIFICATION_STYLES: Record<
  ClassificationType,
  { badge: string; border: string; icon: typeof CheckCircle2 }
> = {
  Confirmed: {
    badge: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    border: 'border-l-4 border-l-emerald-600',
    icon: CheckCircle2,
  },
  Unclear: {
    badge: 'bg-amber-50 text-amber-800 border-amber-200',
    border: 'border-l-4 border-l-amber-500',
    icon: AlertTriangle,
  },
  Missing: {
    badge: 'bg-rose-50 text-rose-800 border-rose-200',
    border: 'border-l-4 border-l-rose-500',
    icon: HelpCircle,
  },
};

const RESOLUTION_LABELS: Record<ResolutionStatus, string> = {
  confirmed_by_client: 'Confirmed by client',
  awaiting_confirmation: 'Awaiting confirmation',
  not_applicable: 'Not applicable',
  unconfirmed: 'Unconfirmed',
};

export function AnalysisView({
  analysis,
  requirements,
  onUpdateRequirement,
  onHighlightQuote,
  onOpenLabForRequirement,
  onGoToQuestions,
}: AnalysisViewProps) {
  const [filter, setFilter] = useState<'All' | ClassificationType>('All');
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState('');
  const [showValidation, setShowValidation] = useState(false);
  const [expandedRiskFactors, setExpandedRiskFactors] = useState<Record<string, boolean>>({});

  const labReqIds = new Set(analysis.interpretation_lab.map((l) => l.requirement_id));
  const reqMap = new Map(requirements.map((r) => [r.id, r]));

  const filteredReqs =
    filter === 'All'
      ? requirements
      : requirements.filter((r) => r.classification === filter);

  const confirmedCount = requirements.filter((r) => r.classification === 'Confirmed').length;
  const unclearCount = requirements.filter((r) => r.classification === 'Unclear').length;
  const missingCount = requirements.filter((r) => r.classification === 'Missing').length;
  const unresolvedRiskCount = analysis.risk_radar.filter((risk) => {
    const req = reqMap.get(risk.requirement_id);
    return !req || (req.resolution_status !== 'confirmed_by_client' && req.resolution_status !== 'not_applicable');
  }).length;

  const startEdit = (req: RequirementItem) => {
    setEditingId(req.id);
    setEditDraft(req.user_edited_text || `${req.title}: ${req.description}`);
  };

  const saveEdit = (id: string) => {
    onUpdateRequirement(id, { user_edited_text: editDraft.trim() || null });
    setEditingId(null);
  };

  return (
    <div className="space-y-6">
      {/* Honest Fallback Disclosure (if Live AI failed and deterministic fallback was used) */}
      {analysis.fallback_triggered && analysis.fallback_reason && (
        <div className="flex items-start gap-3 rounded-2xl border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
          <div>
            <div className="font-semibold">Deterministic Fallback Active</div>
            <p className="mt-0.5 leading-relaxed">{analysis.fallback_reason}</p>
          </div>
        </div>
      )}

      {/* Low-Signal / Non-Actionable Input Notice */}
      {analysis.low_signal_warning && (
        <div className="flex items-start gap-3 rounded-2xl border border-slate-300 bg-slate-50 p-4 text-xs text-slate-900">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-slate-700" />
          <div>
            <div className="font-semibold">Low Actionable Detail Detected</div>
            <p className="mt-0.5 leading-relaxed">{analysis.low_signal_warning}</p>
          </div>
        </div>
      )}

      {/* KPI Summary Bar */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm">
          <div className="text-xs font-medium text-mutedInk">Confirmed</div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-emerald-700">{confirmedCount}</span>
            <span className="text-xs text-mutedInk">evidence-backed</span>
          </div>
        </div>
        <div className="rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm">
          <div className="text-xs font-medium text-mutedInk">Unclear / Ambiguous</div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-amber-700">{unclearCount}</span>
            <span className="text-xs text-mutedInk">need alignment</span>
          </div>
        </div>
        <div className="rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm">
          <div className="text-xs font-medium text-mutedInk">Missing Decisions</div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-rose-700">{missingCount}</span>
            <span className="text-xs text-mutedInk">zero fabricated quotes</span>
          </div>
        </div>
        <div className="rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm">
          <div className="text-xs font-medium text-mutedInk">Quote Verification</div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-ink">
              {analysis.summary_stats.verified_quote_rate}%
            </span>
            <span className="text-xs text-mutedInk">verified in source</span>
          </div>
        </div>
      </div>

      {/* Conflicts Alert */}
      {analysis.conflicts.length > 0 && (
        <div className="rounded-2xl border border-rose-200 bg-rose-50/80 p-5">
          <div className="flex items-start gap-3">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-rose-700" />
            <div className="space-y-2">
              <div className="text-sm font-semibold text-rose-900">
                Potential Scope or Timeline Conflict Detected ({analysis.conflicts.length})
              </div>
              {analysis.conflicts.map((c) => (
                <div key={c.id} className="space-y-1.5 text-sm text-rose-800">
                  <p className="font-medium">{c.title}</p>
                  <p className="text-xs leading-relaxed text-rose-700">{c.description}</p>
                  {c.quotes.length > 0 && (
                    <div className="flex flex-wrap gap-2 pt-1">
                      {c.quotes.map((q, idx) => (
                        <button
                          key={idx}
                          type="button"
                          onClick={() => onHighlightQuote(q)}
                          className="rounded-lg border border-rose-200 bg-white/80 px-2.5 py-1 text-left text-xs italic text-rose-900 hover:bg-white"
                        >
                          "{q}"
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Main Grid: Requirements List + Project Risk Radar */}
      <div className="grid gap-6 xl:grid-cols-12">
        {/* Left: Three-State Classification Cards */}
        <div className="space-y-4 xl:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-lg font-semibold text-ink">
              Extracted Requirements & Decisions
            </h2>
            <div className="flex flex-wrap gap-1.5">
              {(['All', 'Confirmed', 'Unclear', 'Missing'] as const).map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => setFilter(tab)}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                    filter === tab
                      ? 'bg-ink text-white'
                      : 'border border-stoneBorder bg-surface text-mutedInk hover:text-ink'
                  }`}
                >
                  {tab}
                </button>
              ))}
            </div>
          </div>

          {filteredReqs.length === 0 ? (
            <div className="rounded-2xl border border-stoneBorder bg-surface p-8 text-center text-sm text-mutedInk">
              No items match the "{filter}" filter for this request.
            </div>
          ) : (
            <div className="space-y-3">
              {filteredReqs.map((req) => {
                const style = CLASSIFICATION_STYLES[req.classification];
                const Icon = style.icon;
                const hasLab = labReqIds.has(req.id);
                const isEditing = editingId === req.id;

                return (
                  <div
                    key={req.id}
                    onMouseEnter={() => onHighlightQuote(req.source_quote)}
                    className={`rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm transition hover:border-olive/40 ${style.border}`}
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${style.badge}`}
                        >
                          <Icon className="h-3.5 w-3.5" />
                          {req.classification}
                        </span>
                        <span className="rounded-full bg-canvas px-2.5 py-0.5 text-[11px] font-medium uppercase tracking-wide text-mutedInk">
                          {req.category}
                        </span>
                        <span className="rounded-full border border-stoneBorder px-2 py-0.5 text-[11px] font-medium text-mutedInk">
                          {req.impact_level} impact
                        </span>
                      </div>

                      <select
                        aria-label={`Resolution status for ${req.title}`}
                        value={req.resolution_status}
                        onChange={(e) =>
                          onUpdateRequirement(req.id, {
                            resolution_status: e.target.value as ResolutionStatus,
                          })
                        }
                        className="rounded-lg border border-stoneBorder bg-canvas px-2.5 py-1 text-xs font-medium text-ink focus:border-olive focus:outline-none"
                      >
                        {Object.entries(RESOLUTION_LABELS).map(([val, label]) => (
                          <option key={val} value={val}>
                            {label}
                          </option>
                        ))}
                      </select>
                    </div>

                    <h3 className="mt-2.5 text-sm font-semibold text-ink">{req.title}</h3>

                    {isEditing ? (
                      <div className="mt-2 space-y-2">
                        <textarea
                          value={editDraft}
                          onChange={(e) => setEditDraft(e.target.value)}
                          rows={2}
                          className="w-full rounded-xl border border-olive/50 bg-canvas p-2.5 text-xs text-ink focus:outline-none"
                        />
                        <div className="flex gap-2">
                          <button
                            type="button"
                            onClick={() => saveEdit(req.id)}
                            className="rounded-lg bg-ink px-3 py-1 text-xs font-medium text-white hover:bg-ink/90"
                          >
                            Save Edit
                          </button>
                          <button
                            type="button"
                            onClick={() => setEditingId(null)}
                            className="rounded-lg border border-stoneBorder px-3 py-1 text-xs font-medium text-mutedInk hover:text-ink"
                          >
                            Cancel
                          </button>
                        </div>
                      </div>
                    ) : (
                      <p className="mt-1 text-xs leading-relaxed text-mutedInk">
                        {req.user_edited_text ? (
                          <span className="font-medium text-ink">
                            [Edited] {req.user_edited_text}
                          </span>
                        ) : (
                          req.description
                        )}
                      </p>
                    )}

                    {req.confirmed_meaning && (
                      <div className="mt-2 rounded-lg border border-emerald-200 bg-emerald-50/70 px-3 py-1.5 text-xs text-emerald-900">
                        <span className="font-semibold">Selected meaning:</span> {req.confirmed_meaning}
                      </div>
                    )}

                    {/* Source Quote Traceability */}
                    {req.source_quote ? (
                      <button
                        type="button"
                        onClick={() => onHighlightQuote(req.source_quote)}
                        className="mt-3 flex w-full items-start gap-2 rounded-xl border border-stoneBorder bg-canvas/80 p-2.5 text-left text-xs text-ink hover:bg-olive-light/40"
                      >
                        <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-olive" />
                        <div className="flex-1">
                          <span className="italic">"{req.source_quote}"</span>
                          {req.quote_verified && (
                            <span className="ml-2 inline-flex items-center gap-0.5 rounded bg-emerald-100 px-1.5 py-0.5 font-mono text-[10px] font-medium text-emerald-800">
                              <ShieldCheck className="h-2.5 w-2.5" /> Verified
                            </span>
                          )}
                        </div>
                      </button>
                    ) : (
                      <div className="mt-3 rounded-xl border border-dashed border-stoneBorder bg-canvas/50 px-3 py-2 text-[11px] text-mutedInk">
                        {req.classification === 'Missing'
                          ? 'No source quotation — item is missing from the client request (never fabricated).'
                          : req.verification_note || 'No verbatim source quotation attached.'}
                      </div>
                    )}

                    {req.ambiguity_reason && (
                      <p className="mt-2 text-xs text-amber-800">
                        <span className="font-semibold">Why flagged:</span> {req.ambiguity_reason}
                      </p>
                    )}

                    <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-stoneBorder/70 pt-2.5">
                      <button
                        type="button"
                        onClick={() => startEdit(req)}
                        className="inline-flex items-center gap-1 rounded-lg border border-stoneBorder px-2.5 py-1 text-xs font-medium text-mutedInk hover:bg-canvas hover:text-ink"
                      >
                        <Edit3 className="h-3 w-3" /> Edit wording
                      </button>
                      {req.user_edited_text && (
                        <button
                          type="button"
                          onClick={() => onUpdateRequirement(req.id, { user_edited_text: null })}
                          className="inline-flex items-center gap-1 rounded-lg border border-stoneBorder px-2.5 py-1 text-xs font-medium text-mutedInk hover:bg-canvas hover:text-ink"
                        >
                          <RotateCcw className="h-3 w-3" /> Reset edit
                        </button>
                      )}
                      {hasLab && (
                        <button
                          type="button"
                          onClick={() => onOpenLabForRequirement(req.id)}
                          className="inline-flex items-center gap-1 rounded-lg bg-olive-light px-2.5 py-1 text-xs font-semibold text-olive-dark hover:bg-olive/20"
                        >
                          <FlaskConical className="h-3 w-3" /> Open in Interpretation Lab
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Right: Project Risk Radar & AI Safeguard Audit */}
        <div className="space-y-4 xl:col-span-5">
          <div className="rounded-2xl border border-stoneBorder bg-surface p-5 shadow-sm">
            <div className="flex items-center justify-between gap-2">
              <div>
                <h2 className="text-base font-semibold text-ink">
                  Project Risk Radar ({unresolvedRiskCount} open)
                </h2>
                <p className="text-xs text-mutedInk">
                  Explainable impact priority & consequences of leaving decisions unresolved
                </p>
              </div>
              <button
                type="button"
                onClick={onGoToQuestions}
                className="rounded-lg border border-stoneBorder px-2.5 py-1 text-xs font-medium text-ink hover:bg-canvas"
              >
                View Questions →
              </button>
            </div>

            {analysis.risk_radar.length === 0 ? (
              <div className="mt-4 rounded-xl border border-dashed border-stoneBorder bg-canvas p-4 text-xs text-mutedInk">
                No unresolved risks identified for this request.
              </div>
            ) : (
              <div className="mt-4 space-y-3">
                {analysis.risk_radar.map((risk, idx) => {
                  const linkedReq = reqMap.get(risk.requirement_id);
                  const isResolved =
                    linkedReq?.resolution_status === 'confirmed_by_client' ||
                    linkedReq?.resolution_status === 'not_applicable';
                  const factorsOpen = Boolean(expandedRiskFactors[risk.id]);

                  return (
                    <div
                      key={risk.id}
                      onMouseEnter={() => onHighlightQuote(risk.source_quote ?? null)}
                      className={`rounded-xl border p-3.5 transition ${
                        isResolved
                          ? 'border-emerald-200 bg-emerald-50/40 opacity-80'
                          : 'border-stoneBorder bg-canvas/70'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <span className="text-xs font-semibold text-ink">
                          #{idx + 1} · {risk.title}
                        </span>
                        <span
                          className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                            isResolved
                              ? 'bg-emerald-100 text-emerald-800'
                              : risk.severity === 'Critical'
                                ? 'bg-rose-100 text-rose-800'
                                : risk.severity === 'High'
                                  ? 'bg-amber-100 text-amber-800'
                                  : 'bg-slate-100 text-slate-700'
                          }`}
                        >
                          {isResolved ? 'Resolved' : `${risk.severity} (${risk.risk_score}/100)`}
                        </span>
                      </div>

                      <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-stoneBorder">
                        <div
                          className={`h-full rounded-full ${
                            isResolved
                              ? 'bg-emerald-600'
                              : risk.severity === 'Critical'
                                ? 'bg-rose-600'
                                : risk.severity === 'High'
                                  ? 'bg-amber-500'
                                  : 'bg-olive'
                          }`}
                          style={{ width: `${risk.risk_score}%` }}
                        />
                      </div>

                      <div className="mt-2 flex flex-wrap items-center gap-1.5 text-[11px] text-mutedInk">
                        <span className="font-medium text-ink">{risk.impact_area}</span>
                        {risk.classification && (
                          <span className="rounded bg-white px-1.5 py-0.5 text-[10px] font-medium text-ink ring-1 ring-stoneBorder">
                            {risk.classification}
                          </span>
                        )}
                        {risk.dependency_count > 0 && (
                          <span>· Shapes {risk.dependency_count} downstream item(s)</span>
                        )}
                      </div>

                      {risk.consequence && (
                        <p className="mt-2 text-xs leading-relaxed text-ink">
                          <span className="font-semibold">Consequence if unresolved:</span>{' '}
                          {risk.consequence}
                        </p>
                      )}

                      {risk.source_quote ? (
                        <button
                          type="button"
                          onClick={() => onHighlightQuote(risk.source_quote ?? null)}
                          className="mt-2 block text-left text-[11px] italic text-olive-dark hover:underline"
                        >
                          Evidence: "{risk.source_quote}"
                        </button>
                      ) : (
                        <div className="mt-1.5 text-[11px] text-rose-700">
                          Evidence link: Missing from original request
                        </div>
                      )}

                      {risk.score_factors && risk.score_factors.length > 0 && (
                        <div className="mt-2 border-t border-stoneBorder/70 pt-2">
                          <button
                            type="button"
                            onClick={() =>
                              setExpandedRiskFactors((prev) => ({
                                ...prev,
                                [risk.id]: !prev[risk.id],
                              }))
                            }
                            className="inline-flex items-center gap-1 text-[11px] font-semibold text-olive-dark hover:underline"
                          >
                            {factorsOpen ? 'Hide' : 'Why this priority?'} ({risk.score_factors.length} criteria)
                            {factorsOpen ? (
                              <ChevronUp className="h-3 w-3" />
                            ) : (
                              <ChevronDown className="h-3 w-3" />
                            )}
                          </button>
                          {factorsOpen && (
                            <ul className="mt-1.5 space-y-1 text-[11px] text-mutedInk">
                              {risk.score_factors.map((f, fIdx) => (
                                <li key={fIdx} className="flex justify-between gap-2">
                                  <span>
                                    <strong className="text-ink">{f.label}:</strong> {f.detail}
                                  </span>
                                  <span className="shrink-0 font-mono font-semibold text-ink">
                                    +{f.points}
                                  </span>
                                </li>
                              ))}
                            </ul>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Pipeline Validation & Safeguards Card */}
          <div className="rounded-2xl border border-stoneBorder bg-surface p-5 shadow-sm">
            <button
              type="button"
              onClick={() => setShowValidation((v) => !v)}
              className="flex w-full items-center justify-between text-left"
            >
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-olive" />
                <div>
                  <div className="text-sm font-semibold text-ink">
                    Pipeline Validation & Responsible AI Audit
                  </div>
                  <div className="text-xs text-mutedInk">
                    {analysis.validation_report.quotes_verified}/
                    {analysis.validation_report.quotes_checked} quotes verified ·{' '}
                    {analysis.validation_report.quotes_downgraded} downgraded · Mode: {analysis.mode.toUpperCase()}
                  </div>
                </div>
              </div>
              {showValidation ? (
                <ChevronUp className="h-4 w-4 text-mutedInk" />
              ) : (
                <ChevronDown className="h-4 w-4 text-mutedInk" />
              )}
            </button>

            {showValidation && (
              <div className="mt-4 space-y-3 border-t border-stoneBorder pt-3 text-xs text-mutedInk">
                <div>
                  <div className="font-semibold text-ink">Executed Stages</div>
                  <ul className="mt-1 list-disc space-y-1 pl-4">
                    {analysis.validation_report.stages_executed.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <div className="font-semibold text-ink">Active Safeguards</div>
                  <ul className="mt-1 list-disc space-y-1 pl-4">
                    {analysis.validation_report.safeguards_applied.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
                <p className="rounded-xl bg-canvas p-3 text-[11px] leading-relaxed text-ink">
                  {analysis.responsible_ai_notice}
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
