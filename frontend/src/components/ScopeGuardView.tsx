import { useState } from 'react';
import {
  AlertTriangle,
  Check,
  Copy,
  FileCheck2,
  GitCompare,
  Loader2,
  Quote,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import type {
  BriefResponse,
  ScopeChangeStatus,
  ScopeCompareResponse,
  ScopeReviewDecision,
} from '../types';
import { copyTextSafely } from '../utils/clipboard';

interface ScopeGuardViewProps {
  followUpText: string;
  sampleFollowUp?: string;
  brief: BriefResponse | null;
  result: ScopeCompareResponse | null;
  loading: boolean;
  error: string | null;
  onChangeText: (val: string) => void;
  onCompare: () => void;
}

const STATUS_BADGE: Record<ScopeChangeStatus, string> = {
  Added: 'bg-blue-50 text-blue-800 border-blue-200',
  Modified: 'bg-amber-50 text-amber-800 border-amber-200',
  Conflict: 'bg-rose-50 text-rose-800 border-rose-200',
  Existing: 'bg-emerald-50 text-emerald-800 border-emerald-200',
};

const DECISIONS: ScopeReviewDecision[] = [
  'Pending Review',
  'Keep Separate (Phase 2)',
  'Accept Manually',
  'Push Back',
];

export function ScopeGuardView({
  followUpText,
  sampleFollowUp,
  brief,
  result,
  loading,
  error,
  onChangeText,
  onCompare,
}: ScopeGuardViewProps) {
  const [showSampleApplied, setShowSampleApplied] = useState(false);
  const [decisions, setDecisions] = useState<Record<string, ScopeReviewDecision>>({});
  const [copiedReply, setCopiedReply] = useState(false);

  const loadSampleFollowUp = () => {
    if (!sampleFollowUp) return;
    onChangeText(sampleFollowUp);
    setShowSampleApplied(true);
    setTimeout(() => setShowSampleApplied(false), 1800);
  };

  const buildImpactSummaryReply = () => {
    if (!result) return '';
    const lines = [
      `Subject: Scope Guard Review — ${brief?.project_title || 'Project Baseline'}`,
      '',
      'Hi,',
      '',
      'Thanks for the follow-up! I compared your new message against our agreed baseline brief so we stay aligned on scope and timeline:',
      '',
    ];
    result.changes.forEach((c, idx) => {
      const decision = decisions[c.id] || 'Pending Review';
      lines.push(`${idx + 1}. [${c.status}] ${c.title} — Status: ${decision}`);
      lines.push(`   • Impact: ${c.impact_summary || c.explanation}`);
      lines.push(`   • Next step: ${c.recommended_action}`);
    });
    lines.push('', 'Let me know how you would like to proceed before we lock any changes into the brief.');
    return lines.join('\n');
  };

  const handleCopyReply = async () => {
    const ok = await copyTextSafely(buildImpactSummaryReply());
    if (ok) {
      setCopiedReply(true);
      setTimeout(() => setCopiedReply(false), 2000);
    }
  };

  const trimmedLen = followUpText.trim().length;

  return (
    <div className="space-y-6">
      {/* Agreed Brief Baseline Context */}
      {brief && (
        <div className="rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <FileCheck2 className="h-4 w-4 text-olive" />
              <span className="text-xs font-semibold text-ink">
                Comparing Against Agreed Baseline: {brief.project_title}
              </span>
            </div>
            <div className="flex gap-2 text-[11px]">
              <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 font-semibold text-emerald-800">
                {brief.confirmed_deliverables.filter((d) => d.status === 'Confirmed').length} Confirmed Deliverables
              </span>
              <span className="rounded-full bg-amber-50 px-2.5 py-0.5 font-semibold text-amber-800">
                {brief.to_be_confirmed.length} To be confirmed
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Input Card */}
      <div className="rounded-2xl border border-stoneBorder bg-surface p-5 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-olive">
              <GitCompare className="h-4 w-4" /> Scope Guard
            </div>
            <h2 className="mt-1 text-lg font-semibold text-ink">
              Compare Follow-Up Message Against Baseline
            </h2>
            <p className="text-xs text-mutedInk">
              Paste a later email or chat message from the client to flag added, modified, conflicting, or already-covered scope.
            </p>
          </div>
          {sampleFollowUp && (
            <button
              type="button"
              onClick={loadSampleFollowUp}
              className="rounded-xl border border-stoneBorder bg-canvas px-3 py-1.5 text-xs font-semibold text-ink hover:bg-olive-light/60"
            >
              {showSampleApplied ? 'Sample Loaded!' : 'Load Sample Follow-Up'}
            </button>
          )}
        </div>

        <textarea
          value={followUpText}
          onChange={(e) => onChangeText(e.target.value)}
          rows={4}
          placeholder="Paste a follow-up client message here (e.g., new features, tighter deadline, or removed items)..."
          className="mt-4 w-full rounded-xl border border-stoneBorder bg-canvas/80 p-3.5 text-sm text-ink focus:border-olive focus:outline-none"
        />

        {error && (
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
            <span>{error}</span>
            {trimmedLen >= 10 && !loading && (
              <button
                type="button"
                onClick={onCompare}
                className="rounded-lg border border-rose-300 bg-white px-2.5 py-1 font-semibold text-rose-900 hover:bg-rose-100"
              >
                Retry Comparison
              </button>
            )}
          </div>
        )}

        <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
          <span className="text-xs text-mutedInk">
            {trimmedLen < 10
              ? `Enter at least ${10 - trimmedLen} more character(s) to compare.`
              : `${trimmedLen} characters ready for baseline comparison.`}
          </span>
          <button
            type="button"
            onClick={onCompare}
            disabled={loading || trimmedLen < 10}
            className="inline-flex items-center gap-2 rounded-xl bg-ink px-4 py-2 text-xs font-semibold text-white hover:bg-ink/90 disabled:opacity-50"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <GitCompare className="h-4 w-4" />}
            Compare Against Current Baseline
          </button>
        </div>
      </div>

      {/* Results */}
      {result && (
        <div className="space-y-4">
          {result.fallback_triggered && result.fallback_reason && (
            <div className="flex items-start gap-2.5 rounded-2xl border border-amber-300 bg-amber-50 p-3.5 text-xs text-amber-950">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
              <span>{result.fallback_reason}</span>
            </div>
          )}

          {/* Safeguard Notice + Copy Scope Impact Reply */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-200 bg-amber-50/70 p-4">
            <div className="flex items-start gap-2.5 text-xs text-amber-950">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
              <span>
                <strong>No Auto-Approval Guardrail:</strong>{' '}
                {result.safeguard_notice ||
                  'Scope Guard never auto-approves additions, modifications, or conflicts.'}
              </span>
            </div>
            <button
              type="button"
              onClick={handleCopyReply}
              className="inline-flex items-center gap-1.5 rounded-xl bg-ink px-3 py-1.5 text-xs font-semibold text-white hover:bg-ink/90"
            >
              {copiedReply ? <Check className="h-3.5 w-3.5 text-emerald-300" /> : <Copy className="h-3.5 w-3.5" />}
              {copiedReply ? 'Copied Scope Reply!' : 'Copy Client Impact Reply'}
            </button>
          </div>

          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {(['Added', 'Modified', 'Conflict', 'Existing'] as const).map((key) => (
              <div key={key} className="rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm">
                <div className="text-xs text-mutedInk">{key}</div>
                <div className="mt-1 text-2xl font-bold text-ink">{result.summary[key] ?? 0}</div>
              </div>
            ))}
          </div>

          <div className="space-y-3">
            {result.changes.map((c) => {
              const currentDecision = decisions[c.id] || 'Pending Review';

              return (
                <div
                  key={c.id}
                  className="rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-sm font-semibold text-ink">{c.title}</h3>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full border border-stoneBorder bg-canvas px-2 py-0.5 text-[10px] font-medium text-mutedInk">
                        {currentDecision}
                      </span>
                      <span
                        className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${STATUS_BADGE[c.status]}`}
                      >
                        {c.status}
                      </span>
                    </div>
                  </div>

                  {/* Dual Evidence Grid: New Request vs Agreed Baseline */}
                  <div className="mt-3 grid gap-2.5 md:grid-cols-2">
                    <div className="rounded-xl border border-stoneBorder bg-canvas p-3 text-xs">
                      <div className="mb-1 text-[10px] font-semibold uppercase tracking-wide text-mutedInk">
                        Follow-Up Request Evidence
                      </div>
                      {c.source_quote ? (
                        <div className="flex items-start gap-1.5 text-ink">
                          <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-olive" />
                          <div>
                            <span className="italic">"{c.source_quote}"</span>
                            {c.quote_verified && (
                              <span className="ml-1.5 inline-flex items-center gap-0.5 rounded bg-emerald-100 px-1.5 py-0.5 font-mono text-[10px] font-medium text-emerald-800">
                                <ShieldCheck className="h-2.5 w-2.5" /> Verified
                              </span>
                            )}
                          </div>
                        </div>
                      ) : (
                        <span className="text-mutedInk">No verbatim quote extracted.</span>
                      )}
                    </div>

                    <div className="rounded-xl border border-stoneBorder bg-canvas p-3 text-xs">
                      <div className="mb-1 flex items-center justify-between text-[10px] font-semibold uppercase tracking-wide text-mutedInk">
                        <span>Agreed Brief / Baseline Evidence</span>
                        {c.baseline_status && (
                          <span className="rounded bg-white px-1.5 py-0.5 text-[10px] text-ink ring-1 ring-stoneBorder">
                            {c.baseline_status}
                          </span>
                        )}
                      </div>
                      <p className="text-ink">
                        {c.baseline_evidence ||
                          (c.related_baseline_title
                            ? `Related baseline item: ${c.related_baseline_title}`
                            : 'Not present in the initial agreed brief.')}
                      </p>
                    </div>
                  </div>

                  <p className="mt-2.5 text-xs text-mutedInk">
                    <span className="font-semibold text-ink">Why classified as {c.status}:</span>{' '}
                    {c.explanation}
                  </p>
                  {c.impact_summary && (
                    <p className="mt-1 text-xs text-mutedInk">
                      <span className="font-semibold text-ink">Impact:</span> {c.impact_summary}
                    </p>
                  )}
                  <p className="mt-1 text-xs font-medium text-olive-dark">
                    Recommended action: {c.recommended_action}
                  </p>

                  {/* Manual Human Review Selector */}
                  <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-stoneBorder/70 pt-2.5">
                    <span className="mr-1 text-[11px] font-medium text-mutedInk">Your review:</span>
                    {DECISIONS.map((dec) => (
                      <button
                        key={dec}
                        type="button"
                        onClick={() => setDecisions((prev) => ({ ...prev, [c.id]: dec }))}
                        className={`rounded-lg px-2.5 py-1 text-[11px] font-medium transition ${
                          currentDecision === dec
                            ? 'bg-ink text-white'
                            : 'border border-stoneBorder bg-canvas text-mutedInk hover:text-ink'
                        }`}
                      >
                        {dec}
                      </button>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
