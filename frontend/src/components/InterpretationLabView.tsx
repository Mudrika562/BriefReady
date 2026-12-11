import { Check, FlaskConical, HelpCircle, Quote, ShieldAlert } from 'lucide-react';
import type { InterpretationLabItem, RequirementItem } from '../types';

interface InterpretationLabViewProps {
  labItems: InterpretationLabItem[];
  requirements: RequirementItem[];
  focusedReqId: string | null;
  onSelectInterpretation: (
    reqId: string,
    optionId: string,
    confirmedLabel: string
  ) => void;
  onMarkAwaitingConfirmation: (reqId: string) => void;
  onHighlightQuote: (quote: string | null) => void;
}

export function InterpretationLabView({
  labItems,
  requirements,
  focusedReqId,
  onSelectInterpretation,
  onMarkAwaitingConfirmation,
  onHighlightQuote,
}: InterpretationLabViewProps) {
  const reqMap = new Map(requirements.map((r) => [r.id, r]));

  if (labItems.length === 0) {
    return (
      <div className="rounded-2xl border border-stoneBorder bg-surface p-8 text-center shadow-sm">
        <FlaskConical className="mx-auto h-8 w-8 text-olive" />
        <h2 className="mt-3 text-lg font-semibold text-ink">
          No Ambiguous Phrases Flagged for Interpretation Lab
        </h2>
        <p className="mt-1 text-sm text-mutedInk">
          All extracted items were clear or missing outright. Check the Analysis or Clarification Questions tabs.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      {/* Responsible AI Guardrail Banner */}
      <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50/80 p-4">
        <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
        <div className="text-xs leading-relaxed text-amber-950">
          <span className="font-semibold">Interpretation Lab Safeguard:</span> Every interpretation below is
          an <span className="font-semibold underline">unconfirmed possibility</span>, never an approved
          requirement. Compare how each meaning affects scope and effort, ask the client, and mark an option
          confirmed only after the client agrees.
        </div>
      </div>

      {labItems.map((lab) => {
        const req = reqMap.get(lab.requirement_id);
        const isFocused = focusedReqId === lab.requirement_id;
        const isConfirmed = req?.resolution_status === 'confirmed_by_client';
        const isAwaiting = req?.resolution_status === 'awaiting_confirmation';

        return (
          <section
            key={lab.requirement_id}
            onMouseEnter={() => onHighlightQuote(lab.source_quote)}
            className={`rounded-2xl border bg-surface p-5 shadow-sm transition ${
              isFocused ? 'border-olive ring-2 ring-olive/20' : 'border-stoneBorder'
            }`}
          >
            <div className="flex flex-wrap items-start justify-between gap-3 border-b border-stoneBorder pb-4">
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="inline-flex items-center gap-1 rounded-full bg-olive-light px-2.5 py-0.5 text-xs font-semibold text-olive-dark">
                    <FlaskConical className="h-3.5 w-3.5" /> Ambiguous Phrase
                  </span>
                  <span className="font-mono text-sm font-semibold text-ink">
                    "{lab.ambiguous_phrase}"
                  </span>
                  {isConfirmed && (
                    <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
                      Confirmed by client
                    </span>
                  )}
                  {isAwaiting && (
                    <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                      Awaiting client confirmation
                    </span>
                  )}
                </div>

                {lab.source_quote && (
                  <p className="flex items-center gap-1.5 text-xs text-mutedInk">
                    <Quote className="h-3.5 w-3.5 text-olive" />
                    <span className="italic">Source: "{lab.source_quote}"</span>
                  </p>
                )}

                <p className="text-xs text-mutedInk">
                  <span className="font-semibold text-ink">Why it matters:</span> {lab.why_it_matters}
                </p>
              </div>

              <button
                type="button"
                onClick={() => onMarkAwaitingConfirmation(lab.requirement_id)}
                className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
                  isAwaiting
                    ? 'border-amber-400 bg-amber-100 text-amber-900'
                    : 'border-stoneBorder bg-canvas text-ink hover:bg-amber-50'
                }`}
              >
                <HelpCircle className="h-3.5 w-3.5" />
                {isAwaiting ? 'Marked Awaiting Confirmation' : 'Flag: Ask Client First'}
              </button>
            </div>

            {/* Plausible Interpretations Grid */}
            <div className="mt-4 grid gap-4 md:grid-cols-2">
              {lab.options.map((opt) => {
                const selected = lab.selected_option_id === opt.id && isConfirmed;

                return (
                  <div
                    key={opt.id}
                    className={`flex flex-col justify-between rounded-2xl border p-4 transition ${
                      selected
                        ? 'border-emerald-500 bg-emerald-50/40 ring-1 ring-emerald-500/40'
                        : 'border-dashed border-stoneBorder bg-canvas/60'
                    }`}
                  >
                    <div className="space-y-2.5">
                      <div className="flex items-start justify-between gap-2">
                        <h4 className="text-sm font-semibold text-ink">{opt.label}</h4>
                        <span
                          className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                            selected
                              ? 'bg-emerald-100 text-emerald-800'
                              : 'bg-slate-200/70 text-slate-700'
                          }`}
                        >
                          {selected ? 'Client Confirmed' : 'AI Possibility · Unconfirmed'}
                        </span>
                      </div>

                      <p className="text-xs leading-relaxed text-ink">{opt.meaning}</p>

                      <div className="space-y-1.5 rounded-xl border border-stoneBorder/80 bg-surface p-3 text-xs">
                        <div>
                          <span className="font-semibold text-ink">Scope Impact: </span>
                          <span className="text-mutedInk">{opt.scope_impact}</span>
                        </div>
                        <div>
                          <span className="font-semibold text-ink">Effort / Timeline: </span>
                          <span className="text-mutedInk">{opt.timeline_effort}</span>
                        </div>
                        {opt.assumptions.length > 0 && (
                          <div>
                            <span className="font-semibold text-ink">Assumptions:</span>
                            <ul className="mt-1 list-disc space-y-0.5 pl-4 text-mutedInk">
                              {opt.assumptions.map((a, idx) => (
                                <li key={idx}>{a}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() =>
                        onSelectInterpretation(
                          lab.requirement_id,
                          opt.id,
                          `${opt.label}: ${opt.meaning}`
                        )
                      }
                      className={`mt-4 inline-flex w-full items-center justify-center gap-1.5 rounded-xl px-3 py-2 text-xs font-semibold transition ${
                        selected
                          ? 'bg-emerald-700 text-white hover:bg-emerald-800'
                          : 'border border-stoneBorder bg-surface text-ink hover:border-olive hover:bg-olive-light/50'
                      }`}
                    >
                      <Check className="h-3.5 w-3.5" />
                      {selected
                        ? 'Confirmed by Client (Click to Keep)'
                        : 'Client Confirmed This Meaning'}
                    </button>
                  </div>
                );
              })}
            </div>

            <div className="mt-4 rounded-xl border border-stoneBorder bg-canvas p-3 text-xs">
              <span className="font-semibold text-ink">Suggested Question for Client: </span>
              <span className="text-mutedInk">{lab.clarification_question}</span>
            </div>
          </section>
        );
      })}
    </div>
  );
}
