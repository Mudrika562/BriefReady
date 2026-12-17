import { useState } from 'react';
import {
  Check,
  CheckSquare,
  Copy,
  Download,
  FileCheck2,
  GitCompare,
  Printer,
  Quote,
  RefreshCw,
  Square,
} from 'lucide-react';
import type { BriefResponse } from '../types';
import { copyTextSafely } from '../utils/clipboard';

interface BriefViewProps {
  brief: BriefResponse | null;
  projectTitle: string;
  clientName: string;
  preparedBy: string;
  customNotes: string;
  loading: boolean;
  onChangeMeta: (patch: {
    projectTitle?: string;
    clientName?: string;
    preparedBy?: string;
    customNotes?: string;
  }) => void;
  onRegenerate: () => void;
  onOpenScopeGuard: () => void;
}

export function BriefView({
  brief,
  projectTitle,
  clientName,
  preparedBy,
  customNotes,
  loading,
  onChangeMeta,
  onRegenerate,
  onOpenScopeGuard,
}: BriefViewProps) {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState<string | null>(null);

  const handleCopyMarkdown = async () => {
    if (!brief) return;
    setCopyError(null);
    const ok = await copyTextSafely(brief.markdown_export);
    if (ok) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } else {
      setCopyError('Clipboard access was blocked. Use Download .md instead.');
    }
  };

  const handleDownloadMarkdown = () => {
    if (!brief) return;
    const blob = new Blob([brief.markdown_export], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${projectTitle.toLowerCase().replace(/[^a-z0-9]+/g, '-') || 'project-brief'}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const confirmedCount = brief
    ? brief.confirmed_deliverables.filter((d) => d.status === 'Confirmed').length +
      brief.constraints_and_timeline.length +
      brief.responsibilities.length
    : 0;
  const openCount = brief ? brief.to_be_confirmed.length : 0;
  const readinessPct =
    confirmedCount + openCount > 0
      ? Math.round((confirmedCount / (confirmedCount + openCount)) * 100)
      : 0;

  return (
    <div className="space-y-6">
      {/* Editable Brief Metadata & Actions */}
      <div className="no-print rounded-2xl border border-stoneBorder bg-surface p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stoneBorder pb-4">
          <div>
            <h2 className="text-lg font-semibold text-ink">Editable Brief & Deliverables Checklist</h2>
            <p className="text-xs text-mutedInk">
              Only client-confirmed items appear as agreed scope. Unresolved items remain clearly marked{' '}
              <span className="font-semibold text-ink">"To be confirmed"</span>.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={onRegenerate}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-xl border border-stoneBorder bg-canvas px-3 py-2 text-xs font-semibold text-ink hover:bg-olive-light/60"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              Sync Brief
            </button>
            <button
              type="button"
              onClick={handleCopyMarkdown}
              disabled={!brief}
              className="inline-flex items-center gap-1.5 rounded-xl bg-ink px-3.5 py-2 text-xs font-semibold text-white hover:bg-ink/90 disabled:opacity-50"
            >
              {copied ? <Check className="h-3.5 w-3.5 text-emerald-300" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? 'Copied Markdown!' : 'Copy Markdown'}
            </button>
            <button
              type="button"
              onClick={handleDownloadMarkdown}
              disabled={!brief}
              className="inline-flex items-center gap-1.5 rounded-xl border border-stoneBorder bg-surface px-3 py-2 text-xs font-semibold text-ink hover:bg-canvas disabled:opacity-50"
            >
              <Download className="h-3.5 w-3.5" /> .md
            </button>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 rounded-xl border border-stoneBorder bg-surface px-3 py-2 text-xs font-semibold text-ink hover:bg-canvas"
            >
              <Printer className="h-3.5 w-3.5" /> Print
            </button>
            <button
              type="button"
              onClick={onOpenScopeGuard}
              className="inline-flex items-center gap-1.5 rounded-xl bg-olive-light px-3 py-2 text-xs font-semibold text-olive-dark hover:bg-olive/20"
            >
              <GitCompare className="h-3.5 w-3.5" /> Protect Scope →
            </button>
          </div>
        </div>

        {copyError && (
          <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
            {copyError}
          </div>
        )}

        <div className="mt-4 grid gap-3 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-mutedInk">Project Title</label>
            <input
              type="text"
              value={projectTitle}
              onChange={(e) => onChangeMeta({ projectTitle: e.target.value })}
              className="w-full rounded-xl border border-stoneBorder bg-canvas px-3 py-2 text-xs font-medium text-ink focus:border-olive focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-mutedInk">Client Name</label>
            <input
              type="text"
              value={clientName}
              onChange={(e) => onChangeMeta({ clientName: e.target.value })}
              className="w-full rounded-xl border border-stoneBorder bg-canvas px-3 py-2 text-xs font-medium text-ink focus:border-olive focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-mutedInk">Prepared By</label>
            <input
              type="text"
              value={preparedBy}
              onChange={(e) => onChangeMeta({ preparedBy: e.target.value })}
              className="w-full rounded-xl border border-stoneBorder bg-canvas px-3 py-2 text-xs font-medium text-ink focus:border-olive focus:outline-none"
            />
          </div>
        </div>

        <div className="mt-3">
          <label className="mb-1 block text-xs font-medium text-mutedInk">
            Additional Notes / Commercial Terms (Optional)
          </label>
          <textarea
            rows={2}
            value={customNotes}
            onChange={(e) => onChangeMeta({ customNotes: e.target.value })}
            placeholder="Add meeting notes, phased rollout notes, or handoff instructions..."
            className="w-full rounded-xl border border-stoneBorder bg-canvas px-3 py-2 text-xs text-ink focus:border-olive focus:outline-none"
          />
        </div>
      </div>

      {/* Rendered Brief Document */}
      {brief ? (
        <article className="rounded-2xl border border-stoneBorder bg-surface p-6 shadow-sm sm:p-8">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-stoneBorder pb-5">
            <div>
              <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-olive">
                <FileCheck2 className="h-4 w-4" /> Alignment Brief
              </div>
              <h1 className="mt-1 font-serif text-3xl text-ink">{brief.project_title}</h1>
              <p className="mt-1 text-xs text-mutedInk">
                Client: <span className="font-semibold text-ink">{clientName || 'Client'}</span> · Prepared by:{' '}
                <span className="font-semibold text-ink">{preparedBy || 'Team Cipher'}</span>
              </p>
            </div>
            <div className="min-w-[170px] rounded-xl border border-stoneBorder bg-canvas px-3.5 py-2.5 text-right text-xs">
              <div className="font-semibold text-ink">
                Brief Readiness: {readinessPct}%
              </div>
              <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-stoneBorder">
                <div
                  className="h-full rounded-full bg-emerald-600 transition-all"
                  style={{ width: `${readinessPct}%` }}
                />
              </div>
              <div className="mt-1.5 flex justify-between gap-2 text-[11px]">
                <span className="text-emerald-700">
                  {brief.confirmed_deliverables.filter((d) => d.status === 'Confirmed').length} Confirmed
                </span>
                <span className="text-amber-700">{brief.to_be_confirmed.length} To be confirmed</span>
              </div>
            </div>
          </div>

          <div className="mt-6 space-y-6">
            {/* Confirmed Scope */}
            <section>
              <h3 className="text-sm font-semibold uppercase tracking-wide text-ink">
                1. Confirmed Scope & Features
              </h3>
              {brief.confirmed_summary.length > 0 ? (
                <ul className="mt-2.5 space-y-2">
                  {brief.confirmed_summary.map((item, idx) => (
                    <li
                      key={idx}
                      className="rounded-xl border border-emerald-200/70 bg-emerald-50/40 px-3.5 py-2.5 text-xs leading-relaxed text-ink"
                    >
                      {item}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 rounded-xl border border-dashed border-stoneBorder bg-canvas p-3 text-xs italic text-mutedInk">
                  To be confirmed — no features have been confirmed by the client yet.
                </p>
              )}
            </section>

            {/* Deliverables Checklist */}
            <section>
              <h3 className="text-sm font-semibold uppercase tracking-wide text-ink">
                2. Deliverables Checklist
              </h3>
              {brief.confirmed_deliverables.length > 0 ? (
                <div className="mt-2.5 space-y-2">
                  {brief.confirmed_deliverables.map((item) => {
                    const ok = item.status === 'Confirmed';
                    return (
                      <div
                        key={item.id}
                        className={`flex items-start gap-3 rounded-xl border p-3 text-xs ${
                          ok
                            ? 'border-stoneBorder bg-canvas/50'
                            : 'border-amber-200 bg-amber-50/40'
                        }`}
                      >
                        {ok ? (
                          <CheckSquare className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />
                        ) : (
                          <Square className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                        )}
                        <div className="flex-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-semibold text-ink">{item.title}</span>
                            <span
                              className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                                ok
                                  ? 'bg-emerald-100 text-emerald-800'
                                  : 'bg-amber-100 text-amber-800'
                              }`}
                            >
                              {item.status}
                            </span>
                          </div>
                          <p className="mt-1 text-mutedInk">{item.detail}</p>
                          {item.source_quote && (
                            <p className="mt-1 flex items-center gap-1 text-[11px] italic text-olive-dark">
                              <Quote className="h-3 w-3 shrink-0" /> "{item.source_quote}"
                            </p>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <p className="mt-2 rounded-xl border border-dashed border-stoneBorder bg-canvas p-3 text-xs italic text-mutedInk">
                  No concrete deliverables extracted yet — mark confirmed items in Analysis or Interpretation Lab.
                </p>
              )}
            </section>

            {/* Constraints & Responsibilities */}
            <div className="grid gap-6 md:grid-cols-2">
              <section>
                <h3 className="text-sm font-semibold uppercase tracking-wide text-ink">
                  3. Constraints, Timeline & Budget
                </h3>
                {brief.constraints_and_timeline.length > 0 ? (
                  <ul className="mt-2 space-y-1.5 text-xs text-ink">
                    {brief.constraints_and_timeline.map((c, i) => (
                      <li key={i} className="rounded-lg bg-canvas px-3 py-2">
                        {c}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-2 text-xs italic text-mutedInk">To be confirmed</p>
                )}
              </section>

              <section>
                <h3 className="text-sm font-semibold uppercase tracking-wide text-ink">
                  4. Responsibilities & Assets
                </h3>
                {brief.responsibilities.length > 0 ? (
                  <ul className="mt-2 space-y-1.5 text-xs text-ink">
                    {brief.responsibilities.map((r, i) => (
                      <li key={i} className="rounded-lg bg-canvas px-3 py-2">
                        {r}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-2 text-xs italic text-mutedInk">To be confirmed</p>
                )}
              </section>
            </div>

            {/* Open Decisions */}
            <section>
              <h3 className="text-sm font-semibold uppercase tracking-wide text-rose-800">
                5. Open Decisions — To Be Confirmed
              </h3>
              {brief.to_be_confirmed.length > 0 ? (
                <ul className="mt-2.5 space-y-2">
                  {brief.to_be_confirmed.map((tbc, idx) => (
                    <li
                      key={idx}
                      className="rounded-xl border border-amber-200 bg-amber-50/60 px-3.5 py-2.5 text-xs text-amber-950"
                    >
                      {tbc}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-xs text-emerald-700">
                  All tracked decisions have been confirmed!
                </p>
              )}
            </section>

            {brief.not_applicable_items.length > 0 && (
              <section>
                <h3 className="text-sm font-semibold uppercase tracking-wide text-mutedInk">
                  6. Excluded / Not Applicable
                </h3>
                <ul className="mt-2 space-y-1.5 text-xs text-mutedInk">
                  {brief.not_applicable_items.map((na, idx) => (
                    <li key={idx} className="rounded-lg bg-canvas px-3 py-2 line-through">
                      {na}
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {brief.custom_notes && (
              <section>
                <h3 className="text-sm font-semibold uppercase tracking-wide text-ink">
                  Additional Notes
                </h3>
                <p className="mt-2 whitespace-pre-wrap rounded-xl bg-canvas p-3.5 text-xs text-ink">
                  {brief.custom_notes}
                </p>
              </section>
            )}
          </div>
        </article>
      ) : (
        <div className="rounded-2xl border border-stoneBorder bg-surface p-8 text-center text-sm text-mutedInk">
          Click <strong>Sync Brief</strong> above to compile the latest project brief.
        </div>
      )}
    </div>
  );
}
