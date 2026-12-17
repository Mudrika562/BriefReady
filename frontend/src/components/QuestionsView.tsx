import { useState } from 'react';
import { Check, Copy, Download, MessageSquareText } from 'lucide-react';
import type { ClarificationQuestion, RequirementItem } from '../types';
import { copyTextSafely } from '../utils/clipboard';

interface QuestionsViewProps {
  questions: ClarificationQuestion[];
  requirements: RequirementItem[];
  projectTitle: string;
  onUpdateQuestion: (id: string, patch: Partial<ClarificationQuestion>) => void;
  onHighlightQuote: (quote: string | null) => void;
}

export function QuestionsView({
  questions,
  requirements,
  projectTitle,
  onUpdateQuestion,
  onHighlightQuote,
}: QuestionsViewProps) {
  const [copied, setCopied] = useState(false);
  const [copyError, setCopyError] = useState<string | null>(null);

  const reqMap = new Map(requirements.map((r) => [r.id, r]));
  const selectedQuestions = questions.filter((q) => q.included_in_export);

  const buildClientEmailDraft = () => {
    const lines = [
      `Subject: Quick Clarification Questions — ${projectTitle}`,
      '',
      'Hi,',
      '',
      'Thanks for sharing the project overview! Before we lock in the scope and timeline, could you confirm a few quick details below so we are completely aligned?',
      '',
      ...selectedQuestions.map((q, idx) => `${idx + 1}. ${q.question}`),
      '',
      'Once we confirm these points, I will finalize the project brief and deliverables checklist.',
      '',
      'Best regards,',
    ];
    return lines.join('\n');
  };

  const handleCopy = async () => {
    setCopyError(null);
    const ok = await copyTextSafely(buildClientEmailDraft());
    if (ok) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } else {
      setCopyError('Clipboard access was blocked by the browser. Use Download .txt instead.');
    }
  };

  const handleDownloadTxt = () => {
    const blob = new Blob([buildClientEmailDraft()], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${projectTitle.toLowerCase().replace(/[^a-z0-9]+/g, '-') || 'clarification'}-questions.txt`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-stoneBorder bg-surface p-5 shadow-sm">
        <div>
          <h2 className="text-lg font-semibold text-ink">Prioritized Clarification Questions</h2>
          <p className="text-xs text-mutedInk">
            Ranked by Risk Radar score so you ask the most consequential questions first. Edit any question before copying.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={handleCopy}
            disabled={selectedQuestions.length === 0}
            className="inline-flex items-center gap-2 rounded-xl bg-ink px-4 py-2 text-xs font-semibold text-white transition hover:bg-ink/90 disabled:opacity-50"
          >
            {copied ? <Check className="h-4 w-4 text-emerald-300" /> : <Copy className="h-4 w-4" />}
            {copied ? 'Copied Client Email Draft!' : `Copy ${selectedQuestions.length} Selected Question(s)`}
          </button>
          <button
            type="button"
            onClick={handleDownloadTxt}
            disabled={selectedQuestions.length === 0}
            className="inline-flex items-center gap-1.5 rounded-xl border border-stoneBorder bg-surface px-3 py-2 text-xs font-semibold text-ink hover:bg-canvas disabled:opacity-50"
          >
            <Download className="h-3.5 w-3.5" /> .txt
          </button>
        </div>
      </div>

      {copyError && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs text-amber-900">
          {copyError}
        </div>
      )}

      {questions.length === 0 ? (
        <div className="rounded-2xl border border-stoneBorder bg-surface p-8 text-center text-sm text-mutedInk">
          No open questions generated — all requirements appear resolved.
        </div>
      ) : (
        <div className="space-y-3">
          {questions.map((q) => {
            const linkedReq = reqMap.get(q.requirement_id);
            const isResolved =
              linkedReq?.resolution_status === 'confirmed_by_client' ||
              linkedReq?.resolution_status === 'not_applicable';

            return (
              <div
                key={q.id}
                onMouseEnter={() => onHighlightQuote(q.related_phrase)}
                className={`rounded-2xl border bg-surface p-4 shadow-sm ${
                  isResolved ? 'border-emerald-200/80 opacity-85' : 'border-stoneBorder'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <input
                      type="checkbox"
                      aria-label={`Include question ${q.priority_rank}`}
                      checked={q.included_in_export}
                      onChange={(e) =>
                        onUpdateQuestion(q.id, { included_in_export: e.target.checked })
                      }
                      className="h-4 w-4 rounded border-stoneBorder accent-olive"
                    />
                    <span className="inline-flex items-center gap-1 rounded-full bg-olive-light px-2.5 py-0.5 text-xs font-semibold text-olive-dark">
                      <MessageSquareText className="h-3 w-3" /> Priority #{q.priority_rank}
                    </span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        q.severity === 'Critical'
                          ? 'bg-rose-100 text-rose-800'
                          : q.severity === 'High'
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-slate-100 text-slate-700'
                      }`}
                    >
                      {q.severity} · Risk {q.risk_score}
                    </span>
                    {isResolved && (
                      <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[11px] font-semibold text-emerald-800">
                        Resolved in Brief
                      </span>
                    )}
                  </div>
                </div>

                <div className="mt-3">
                  <textarea
                    aria-label={`Edit question ${q.priority_rank}`}
                    value={q.question}
                    onChange={(e) => onUpdateQuestion(q.id, { question: e.target.value })}
                    rows={2}
                    className="w-full rounded-xl border border-stoneBorder bg-canvas/70 p-3 text-sm text-ink focus:border-olive focus:outline-none"
                  />
                </div>

                <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs text-mutedInk">
                  <span>
                    <span className="font-semibold text-ink">Why it matters:</span> {q.why_asking}
                  </span>
                  {q.related_phrase && (
                    <span className="italic">Refers to: "{q.related_phrase}"</span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
