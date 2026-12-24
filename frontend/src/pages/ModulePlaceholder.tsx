import { Link } from "react-router-dom";
import { ArrowLeft, ArrowRight } from "lucide-react";

interface ModulePlaceholderProps {
  phase: string;
  title: string;
  summary: string;
  highlights: string[];
}

export function ModulePlaceholder({
  phase,
  title,
  summary,
  highlights,
}: ModulePlaceholderProps) {
  return (
    <div className="space-y-8 max-w-3xl">
      <div className="reveal reveal-1 space-y-2 border-b border-border pb-6">
        <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-signal">
          Scheduled for {phase}
        </p>
        <h1 className="font-display text-4xl sm:text-5xl text-ink">{title}</h1>
        <p className="text-[15px] leading-relaxed text-ink-secondary">{summary}</p>
      </div>

      <section className="reveal reveal-2 rounded-lg border border-border bg-surface p-6 shadow-[var(--shadow-paper)] space-y-4">
        <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-ink-muted">
          Planned capabilities
        </p>
        <ul className="space-y-2.5">
          {highlights.map((item, index) => (
            <li
              key={item}
              className="flex items-start gap-3 text-sm text-ink-secondary"
            >
              <span className="font-mono text-[11px] text-accent mt-0.5">
                {String(index + 1).padStart(2, "0")}
              </span>
              <span>{item}</span>
            </li>
          ))}
        </ul>
      </section>

      <div className="reveal reveal-3 flex flex-wrap items-center gap-3">
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 rounded-md border border-border-strong bg-surface px-4 py-2 text-sm font-medium text-ink hover:border-accent hover:text-accent transition-colors"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>Back to Overview</span>
        </Link>
        <Link
          to="/settings"
          className="inline-flex items-center gap-1.5 rounded-md bg-accent px-4 py-2 text-sm font-medium text-[#fffdf9] hover:bg-accent-hover transition-colors"
        >
          <span>Configure your preferences</span>
          <ArrowRight className="h-4 w-4" />
        </Link>
      </div>
    </div>
  );
}
