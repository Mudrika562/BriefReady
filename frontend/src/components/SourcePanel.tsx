import { Eye, FileText, Quote } from 'lucide-react';

interface SourcePanelProps {
  originalText: string;
  highlightedQuote: string | null;
}

export function SourcePanel({ originalText, highlightedQuote }: SourcePanelProps) {
  const renderHighlightedText = () => {
    if (!highlightedQuote) {
      return <span>{originalText}</span>;
    }

    const lowerOrig = originalText.toLowerCase();
    const lowerQuote = highlightedQuote.toLowerCase();
    const idx = lowerOrig.indexOf(lowerQuote);

    if (idx === -1) {
      return <span>{originalText}</span>;
    }

    const before = originalText.slice(0, idx);
    const match = originalText.slice(idx, idx + highlightedQuote.length);
    const after = originalText.slice(idx + highlightedQuote.length);

    return (
      <>
        <span>{before}</span>
        <mark className="rounded bg-amber-200/80 px-1 py-0.5 font-medium text-ink ring-1 ring-amber-400">
          {match}
        </mark>
        <span>{after}</span>
      </>
    );
  };

  return (
    <aside className="rounded-2xl border border-stoneBorder bg-surface p-5 shadow-sm lg:sticky lg:top-6">
      <div className="mb-3 flex items-center justify-between gap-2 border-b border-stoneBorder pb-3">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-olive-light text-olive">
            <FileText className="h-4 w-4" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-ink">Original Client Request</h3>
            <p className="text-xs text-mutedInk">Retained verbatim for evidence traceability</p>
          </div>
        </div>
        <span className="inline-flex items-center gap-1 rounded-full border border-stoneBorder bg-canvas px-2.5 py-0.5 text-[11px] font-medium text-mutedInk">
          <Eye className="h-3 w-3" /> Read-only
        </span>
      </div>

      <div className="max-h-[420px] overflow-y-auto rounded-xl border border-stoneBorder bg-canvas/70 p-4 text-sm leading-relaxed text-ink">
        {renderHighlightedText()}
      </div>

      {highlightedQuote ? (
        <div className="mt-3 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50/70 p-3 text-xs text-amber-900">
          <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" />
          <div>
            <span className="font-semibold">Highlighted evidence span:</span>{' '}
            <span className="italic">"{highlightedQuote}"</span>
          </div>
        </div>
      ) : (
        <p className="mt-3 text-xs text-mutedInk">
          Hover or select any requirement card to highlight its exact supporting phrase in the source text.
        </p>
      )}
    </aside>
  );
}
