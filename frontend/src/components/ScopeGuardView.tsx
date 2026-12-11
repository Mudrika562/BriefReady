import { useState } from 'react';
import { GitCompare, Loader2, Quote, ShieldCheck } from 'lucide-react';
import type { ScopeChangeStatus, ScopeCompareResponse } from '../types';

interface ScopeGuardViewProps {
  followUpText: string;
  sampleFollowUp?: string;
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

export function ScopeGuardView({
  followUpText,
  sampleFollowUp,
  result,
  loading,
  error,
  onChangeText,
  onCompare,
}: ScopeGuardViewProps) {
  const [showSampleApplied, setShowSampleApplied] = useState(false);

  const loadSampleFollowUp = () => {
    if (!sampleFollowUp) return;
    onChangeText(sampleFollowUp);
    setShowSampleApplied(true);
    setTimeout(() => setShowSampleApplied(false), 1800);
  };

  return (
    <div className="space-y-6">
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
          <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
            {error}
          </div>
        )}

        <div className="mt-4 flex justify-end">
          <button
            type="button"
            onClick={onCompare}
            disabled={loading || followUpText.trim().length < 10}
            className="inline-flex items-center gap-2 rounded-xl bg-ink px-4 py-2 text-xs font-semibold text-white hover:bg-ink/90 disabled:opacity-50"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <GitCompare className="h-4 w-4" />}
            Compare Against Current Baseline
          </button>
        </div>
      </div>

      {result && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {(['Added', 'Modified', 'Conflict', 'Existing'] as const).map((key) => (
              <div key={key} className="rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm">
                <div className="text-xs text-mutedInk">{key}</div>
                <div className="mt-1 text-2xl font-bold text-ink">{result.summary[key] ?? 0}</div>
              </div>
            ))}
          </div>

          <div className="space-y-3">
            {result.changes.map((c) => (
              <div
                key={c.id}
                className="rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="text-sm font-semibold text-ink">{c.title}</h3>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${STATUS_BADGE[c.status]}`}
                  >
                    {c.status}
                  </span>
                </div>

                {c.source_quote && (
                  <div className="mt-2.5 flex items-start gap-2 rounded-xl border border-stoneBorder bg-canvas px-3 py-2 text-xs text-ink">
                    <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-olive" />
                    <div>
                      <span className="italic">"{c.source_quote}"</span>
                      {c.quote_verified && (
                        <span className="ml-2 inline-flex items-center gap-0.5 rounded bg-emerald-100 px-1.5 py-0.5 font-mono text-[10px] font-medium text-emerald-800">
                          <ShieldCheck className="h-2.5 w-2.5" /> Verified
                        </span>
                      )}
                    </div>
                  </div>
                )}

                <p className="mt-2.5 text-xs text-mutedInk">{c.explanation}</p>
                {c.related_baseline_title && (
                  <p className="mt-1 text-xs text-mutedInk">
                    <span className="font-semibold text-ink">Related baseline item:</span>{' '}
                    {c.related_baseline_title}
                  </p>
                )}
                <p className="mt-1.5 text-xs font-medium text-olive-dark">
                  Recommended action: {c.recommended_action}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
