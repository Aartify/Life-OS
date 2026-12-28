import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  CalendarClock,
  CheckCircle2,
  Clock,
  Lightbulb,
  Target,
} from "lucide-react";
import { api, ApiError } from "../../services/api";
import type { InsightsOverview, WeeklyReview } from "../../types/api";

export function InsightsPage() {
  const [tab, setTab] = useState<"overview" | "weekly">("overview");
  const [overview, setOverview] = useState<InsightsOverview | null>(null);
  const [review, setReview] = useState<WeeklyReview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const [ov, wr] = await Promise.all([
        api.getInsightsOverview(),
        api.getWeeklyReview(),
      ]);
      setOverview(ov);
      setReview(wr);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Could not load insights.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  return (
    <div className="space-y-8">
      <header className="reveal reveal-1 border-b border-border pb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-1.5">
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-signal">
            Activity &amp; decision support
          </p>
          <h1 className="font-display text-4xl sm:text-5xl text-ink">
            Insights &amp; <span className="italic">Review</span>
          </h1>
          <p className="text-[15px] text-ink-secondary">
            Real execution metrics—completion cadence, estimation calibration, habit consistency, and your structured weekly review.
          </p>
        </div>

        <div className="inline-flex rounded-md border border-border-strong bg-surface p-0.5 self-start sm:self-auto">
          <button
            type="button"
            onClick={() => setTab("overview")}
            className={`rounded px-3.5 py-1.5 text-xs font-medium transition-colors ${
              tab === "overview"
                ? "bg-accent text-[#fffdf9]"
                : "text-ink-secondary hover:text-ink"
            }`}
          >
            Activity Overview
          </button>
          <button
            type="button"
            onClick={() => setTab("weekly")}
            className={`rounded px-3.5 py-1.5 text-xs font-medium transition-colors ${
              tab === "weekly"
                ? "bg-accent text-[#fffdf9]"
                : "text-ink-secondary hover:text-ink"
            }`}
          >
            Weekly Review
          </button>
        </div>
      </header>

      {error && (
        <div
          role="alert"
          className="rounded-md border border-danger/25 bg-danger-soft px-4 py-3 text-sm text-danger flex items-center justify-between"
        >
          <span>{error}</span>
          <button
            type="button"
            onClick={() => void loadData()}
            className="text-xs font-semibold underline"
          >
            Retry
          </button>
        </div>
      )}

      {loading ? (
        <div className="space-y-4">
          <div className="h-28 rounded-lg bg-surface-subtle animate-pulse" />
          <div className="h-48 rounded-lg bg-surface-subtle animate-pulse" />
        </div>
      ) : tab === "overview" && overview ? (
        <div className="space-y-8">
          {/* Completion Cadence */}
          <section className="reveal reveal-2 grid grid-cols-2 gap-3 lg:grid-cols-4">
            <div className="rounded-lg border border-border bg-surface p-4 shadow-[var(--shadow-paper)]">
              <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink-muted">
                Completed today
              </p>
              <p className="mt-1 font-display text-3xl text-ink tabular-nums">
                {overview.completed_today}
              </p>
            </div>
            <div className="rounded-lg border border-border bg-surface p-4 shadow-[var(--shadow-paper)]">
              <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink-muted">
                Last 7 days
              </p>
              <p className="mt-1 font-display text-3xl text-ink tabular-nums">
                {overview.completed_this_week}
              </p>
            </div>
            <div className="rounded-lg border border-border bg-surface p-4 shadow-[var(--shadow-paper)]">
              <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink-muted">
                Last 30 days
              </p>
              <p className="mt-1 font-display text-3xl text-ink tabular-nums">
                {overview.completed_this_month}
              </p>
            </div>
            <div className="rounded-lg border border-border bg-surface p-4 shadow-[var(--shadow-paper)]">
              <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink-muted">
                Open / Overdue
              </p>
              <p className="mt-1 font-display text-3xl text-ink tabular-nums">
                {overview.open_tasks_count}{" "}
                <span className="text-lg text-danger">
                  ({overview.overdue_tasks_count} late)
                </span>
              </p>
            </div>
          </section>

          <div className="reveal reveal-3 grid gap-6 lg:grid-cols-12">
            {/* Planned vs Actual */}
            <section className="lg:col-span-6 rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-4">
              <div className="flex items-center justify-between border-b border-border/70 pb-3">
                <div className="flex items-center gap-2">
                  <Clock className="h-4 w-4 text-accent" />
                  <h2 className="font-display text-2xl text-ink">
                    Planned vs. actual time
                  </h2>
                </div>
                {overview.planned_vs_actual.accuracy_percent !== null && (
                  <span className="font-mono text-xs text-accent">
                    {overview.planned_vs_actual.accuracy_percent}% estimate accuracy
                  </span>
                )}
              </div>

              {overview.planned_vs_actual.compared_task_count === 0 ? (
                <p className="text-xs text-ink-muted">
                  Record actual durations when completing estimated tasks to calibrate your time estimates.
                </p>
              ) : (
                <div className="space-y-3">
                  <div className="flex gap-6 font-mono text-xs text-ink-secondary">
                    <span>
                      Planned: {overview.planned_vs_actual.total_estimated_minutes}m
                    </span>
                    <span>
                      Actual: {overview.planned_vs_actual.total_actual_minutes}m
                    </span>
                  </div>
                  <ul className="divide-y divide-border/70">
                    {overview.planned_vs_actual.recent_comparisons.map((c) => (
                      <li
                        key={c.task_id}
                        className="flex items-center justify-between py-2 text-xs"
                      >
                        <span className="truncate font-medium text-ink">{c.title}</span>
                        <span className="font-mono text-ink-secondary shrink-0">
                          {c.estimated_minutes}m → {c.actual_minutes}m (
                          {c.variance_minutes >= 0 ? `+${c.variance_minutes}` : c.variance_minutes}
                          m)
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </section>

            {/* Workload Distribution by Life Area */}
            <section className="lg:col-span-6 rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-4">
              <h2 className="font-display text-2xl text-ink border-b border-border/70 pb-3">
                Workload by life area
              </h2>
              {overview.workload_by_area.length === 0 ? (
                <p className="text-xs text-ink-muted">No tasks assigned to life areas yet.</p>
              ) : (
                <ul className="space-y-3">
                  {overview.workload_by_area.slice(0, 7).map((w) => (
                    <li key={w.name} className="space-y-1">
                      <div className="flex items-center justify-between text-xs">
                        <span className="flex items-center gap-2 font-medium text-ink">
                          <span
                            className="h-2.5 w-2.5 rounded-full"
                            style={{ backgroundColor: w.color }}
                          />
                          {w.name}
                        </span>
                        <span className="font-mono text-ink-muted">
                          {w.open_tasks} open · {w.completed_tasks_30d} done (30d)
                        </span>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* Frequently Postponed */}
            <section className="lg:col-span-6 rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-4">
              <h2 className="font-display text-2xl text-ink border-b border-border/70 pb-3">
                Frequently postponed
              </h2>
              {overview.frequently_postponed.length === 0 ? (
                <p className="text-xs text-ink-muted">
                  No repeatedly deferred tasks—your commitments are moving cleanly.
                </p>
              ) : (
                <ul className="divide-y divide-border/70">
                  {overview.frequently_postponed.map((item) => (
                    <li
                      key={item.task_id}
                      className="flex items-center justify-between py-2.5 text-xs"
                    >
                      <span className="font-medium text-ink truncate">{item.title}</span>
                      <span className="rounded bg-warning-soft px-2 py-0.5 font-mono text-warning shrink-0">
                        {item.postpone_count}× postponed
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* Habit Consistency */}
            <section className="lg:col-span-6 rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-4">
              <h2 className="font-display text-2xl text-ink border-b border-border/70 pb-3">
                Habit consistency
              </h2>
              {overview.habit_consistency.length === 0 ? (
                <p className="text-xs text-ink-muted">No active habits tracked yet.</p>
              ) : (
                <ul className="space-y-3">
                  {overview.habit_consistency.map((h) => (
                    <li key={h.habit_id} className="space-y-1">
                      <div className="flex items-center justify-between text-xs">
                        <span className="font-medium text-ink">{h.name}</span>
                        <span className="font-mono text-ink-secondary">
                          {h.completions_7d}/7d · {h.streak_days}d streak ·{" "}
                          {h.consistency_percent_30d}% (30d)
                        </span>
                      </div>
                      <div className="h-1.5 rounded-full bg-surface-subtle overflow-hidden">
                        <div
                          className="h-full bg-accent"
                          style={{ width: `${h.consistency_percent_30d}%` }}
                        />
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* Upcoming Deadlines */}
            <section className="lg:col-span-12 rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-4">
              <h2 className="font-display text-2xl text-ink border-b border-border/70 pb-3">
                Upcoming &amp; overdue deadlines (next 14 days)
              </h2>
              {overview.upcoming_deadlines.length === 0 ? (
                <p className="text-xs text-ink-muted">No upcoming deadlines in the next 14 days.</p>
              ) : (
                <ul className="divide-y divide-border/70">
                  {overview.upcoming_deadlines.map((d) => (
                    <li
                      key={`${d.kind}-${d.item_id}`}
                      className="flex items-center justify-between py-2.5 text-xs"
                    >
                      <div className="flex items-center gap-2 min-w-0">
                        <span className="rounded bg-surface-subtle px-1.5 py-0.5 font-mono text-[10px] uppercase text-ink-muted">
                          {d.kind.replace("_", " ")}
                        </span>
                        <span className="truncate font-medium text-ink">{d.title}</span>
                      </div>
                      <span
                        className={`font-mono shrink-0 ${
                          d.is_overdue ? "text-danger font-medium" : "text-ink-secondary"
                        }`}
                      >
                        {d.due_date} (
                        {d.is_overdue
                          ? `${Math.abs(d.days_remaining)}d overdue`
                          : d.days_remaining === 0
                            ? "today"
                            : `in ${d.days_remaining}d`}
                        )
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        </div>
      ) : review ? (
        /* WEEKLY REVIEW TAB — 6 Structured Spec Sections */
        <div className="reveal reveal-2 space-y-6">
          <div className="rounded-lg border border-border bg-surface px-5 py-3 flex items-center justify-between">
            <span className="font-mono text-xs text-ink-secondary">
              Review window: {review.week_start} → {review.week_end}
            </span>
            <Link
              to="/adaptive"
              className="font-mono text-xs text-accent hover:underline"
            >
              Open Adaptive Planner →
            </Link>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            {/* 1. Completed */}
            <section className="rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-3">
              <div className="flex items-center gap-2 text-success">
                <CheckCircle2 className="h-4 w-4" />
                <h2 className="font-display text-2xl text-ink">
                  1. What was completed?
                </h2>
              </div>
              {review.completed_items.length === 0 ? (
                <p className="text-xs text-ink-muted">No completed tasks or milestones logged this week.</p>
              ) : (
                <ul className="space-y-1.5 text-xs text-ink-secondary">
                  {review.completed_items.map((item, idx) => (
                    <li key={idx}>
                      • <span className="text-ink font-medium">{item.title}</span>{" "}
                      <span className="font-mono text-[10px] text-ink-muted">
                        ({item.kind})
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* 2. Unfinished */}
            <section className="rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-3">
              <div className="flex items-center gap-2 text-warning">
                <Clock className="h-4 w-4" />
                <h2 className="font-display text-2xl text-ink">
                  2. What remains unfinished?
                </h2>
              </div>
              {review.unfinished_items.length === 0 ? (
                <p className="text-xs text-ink-muted">No overdue or deferred items carrying over.</p>
              ) : (
                <ul className="space-y-1.5 text-xs text-ink-secondary">
                  {review.unfinished_items.map((item) => (
                    <li key={item.task_id} className="flex justify-between gap-2">
                      <span className="text-ink font-medium truncate">{item.title}</span>
                      <span className="font-mono text-ink-muted shrink-0">
                        {item.due_date ?? "No due date"}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* 3. Goals progressed */}
            <section className="rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-3">
              <div className="flex items-center gap-2 text-accent">
                <Target className="h-4 w-4" />
                <h2 className="font-display text-2xl text-ink">
                  3. Which goals progressed?
                </h2>
              </div>
              {review.progressed_goals.length === 0 ? (
                <p className="text-xs text-ink-muted">No measurable goal progress recorded yet.</p>
              ) : (
                <ul className="space-y-2">
                  {review.progressed_goals.map((g) => (
                    <li key={g.id} className="text-xs space-y-1">
                      <div className="flex justify-between font-medium text-ink">
                        <span>{g.title}</span>
                        <span className="font-mono">{g.progress_percent}%</span>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* 4. Approaching deadlines */}
            <section className="rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-3">
              <div className="flex items-center gap-2 text-signal">
                <CalendarClock className="h-4 w-4" />
                <h2 className="font-display text-2xl text-ink">
                  4. Which deadlines are approaching?
                </h2>
              </div>
              {review.approaching_deadlines.length === 0 ? (
                <p className="text-xs text-ink-muted">No deadlines approaching within 14 days.</p>
              ) : (
                <ul className="space-y-1.5 text-xs">
                  {review.approaching_deadlines.map((d) => (
                    <li key={`${d.kind}-${d.item_id}`} className="flex justify-between gap-2">
                      <span className="truncate font-medium text-ink">{d.title}</span>
                      <span className="font-mono text-ink-secondary shrink-0">{d.due_date}</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* 5. Scheduling conflicts */}
            <section className="rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-3">
              <div className="flex items-center gap-2 text-danger">
                <AlertTriangle className="h-4 w-4" />
                <h2 className="font-display text-2xl text-ink">
                  5. Where did conflicts occur?
                </h2>
              </div>
              {review.scheduling_conflicts.length === 0 ? (
                <p className="text-xs text-ink-muted">No scheduling conflicts or adaptations this week.</p>
              ) : (
                <ul className="space-y-2 text-xs">
                  {review.scheduling_conflicts.map((c, idx) => (
                    <li key={idx} className="space-y-0.5">
                      <p className="font-medium text-ink">{c.title}</p>
                      <p className="text-ink-secondary">{c.detail}</p>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            {/* 6. What should improve next week */}
            <section className="rounded-lg border border-accent/30 bg-surface p-5 shadow-[var(--shadow-paper)] space-y-3">
              <div className="flex items-center gap-2 text-accent">
                <Lightbulb className="h-4 w-4" />
                <h2 className="font-display text-2xl text-ink">
                  6. What should improve next week?
                </h2>
              </div>
              <ul className="space-y-2 text-xs leading-relaxed text-ink-secondary">
                {review.next_week_recommendations.map((rec, idx) => (
                  <li key={idx}>• {rec}</li>
                ))}
              </ul>
            </section>
          </div>
        </div>
      ) : null}
    </div>
  );
}
