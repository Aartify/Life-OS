import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  CalendarPlus,
  Check,
  CheckCircle2,
  Circle,
  Lock,
  Plus,
  Sparkles,
} from "lucide-react";
import { QuickEventModal, QuickTaskModal } from "../../components/QuickModals";
import { ToastStack, type ToastMessage } from "../../components/Toast";
import { useAuth } from "../../hooks/useAuth";
import { api, ApiError } from "../../services/api";
import type { DashboardSummary, LifeArea } from "../../types/api";

function getGreeting(): string {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

function formatDateHeading(): string {
  return new Intl.DateTimeFormat(undefined, {
    weekday: "long",
    month: "long",
    day: "numeric",
    year: "numeric",
  }).format(new Date());
}

function formatTimeRange(startIso: string, endIso: string): string {
  const fmt = new Intl.DateTimeFormat(undefined, {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  });
  return `${fmt.format(new Date(startIso))}–${fmt.format(new Date(endIso))}`;
}

function formatShortDay(iso: string): string {
  return new Intl.DateTimeFormat(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
  }).format(new Date(iso));
}

const PRIORITY_BADGE: Record<string, string> = {
  urgent: "bg-danger-soft text-danger",
  high: "bg-signal-soft text-signal",
  medium: "bg-surface-subtle text-ink-secondary",
  low: "bg-surface-subtle text-ink-muted",
};

export function DashboardPage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [lifeAreas, setLifeAreas] = useState<LifeArea[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [taskModalOpen, setTaskModalOpen] = useState(false);
  const [eventModalOpen, setEventModalOpen] = useState(false);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const pushToast = (kind: "success" | "error", text: string) => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((prev) => [...prev, { id, kind, text }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 3500);
  };

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const [sum, areas] = await Promise.all([
        api.getDashboardSummary(),
        api.listLifeAreas(),
      ]);
      setSummary(sum);
      setLifeAreas(areas);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.detail : "Could not load dashboard summary.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleCompleteTask = async (taskId: string) => {
    try {
      await api.completeTask(taskId);
      pushToast("success", "Task marked complete.");
      await loadData();
    } catch (err) {
      pushToast(
        "error",
        err instanceof ApiError ? err.detail : "Could not complete task.",
      );
    }
  };

  const handleToggleHabit = async (habitId: string, completedToday: boolean) => {
    try {
      await api.logHabit(habitId, { completed: !completedToday });
      await loadData();
    } catch (err) {
      pushToast(
        "error",
        err instanceof ApiError ? err.detail : "Could not update habit.",
      );
    }
  };

  const firstName = user?.full_name.split(" ")[0] ?? "there";
  const stats = summary?.daily_progress;

  return (
    <div className="space-y-8">
      {/* Header + Quick Actions */}
      <section className="reveal reveal-1 border-b border-border pb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-1.5">
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-signal">
            {formatDateHeading()}
          </p>
          <h1 className="font-display text-4xl sm:text-5xl leading-[1.05] text-ink">
            {getGreeting()}, <span className="italic text-accent">{firstName}</span>.
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => setTaskModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-md bg-accent px-3.5 py-2 text-sm font-medium text-[#fffdf9] hover:bg-accent-hover transition-colors"
          >
            <Plus className="h-4 w-4" />
            <span>Quick task</span>
          </button>
          <button
            type="button"
            onClick={() => setEventModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-md border border-border-strong bg-surface px-3.5 py-2 text-sm font-medium text-ink hover:border-accent hover:text-accent transition-colors"
          >
            <CalendarPlus className="h-4 w-4" />
            <span>Quick event</span>
          </button>
          <Link
            to="/adaptive"
            className="inline-flex items-center gap-1.5 rounded-md border border-border bg-surface-subtle/70 px-3 py-2 text-xs font-medium text-ink-secondary hover:text-ink transition-colors"
          >
            <Sparkles className="h-3.5 w-3.5 text-signal" />
            <span>Adapt schedule</span>
          </Link>
        </div>
      </section>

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

      {/* Daily Progress Strip */}
      <section className="reveal reveal-2 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <div className="rounded-lg border border-border bg-surface p-4 shadow-[var(--shadow-paper)]">
          <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink-muted">
            Completed today
          </p>
          <p className="mt-1 font-display text-3xl text-ink tabular-nums">
            {loading ? "–" : stats?.tasks_completed_today ?? 0}
          </p>
          <p className="text-xs text-ink-secondary">
            {stats ? `${stats.tasks_due_today} due today` : "Loading..."}
          </p>
        </div>

        <div className="rounded-lg border border-border bg-surface p-4 shadow-[var(--shadow-paper)]">
          <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink-muted">
            Open &amp; overdue
          </p>
          <p className="mt-1 font-display text-3xl text-ink tabular-nums">
            {loading ? "–" : stats?.pending_count ?? 0}
          </p>
          <p
            className={`text-xs ${
              (stats?.overdue_count ?? 0) > 0 ? "text-danger font-medium" : "text-ink-secondary"
            }`}
          >
            {stats ? `${stats.overdue_count} overdue` : "Loading..."}
          </p>
        </div>

        <div className="rounded-lg border border-border bg-surface p-4 shadow-[var(--shadow-paper)]">
          <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink-muted">
            Scheduled today
          </p>
          <p className="mt-1 font-display text-3xl text-ink tabular-nums">
            {loading
              ? "–"
              : `${((stats?.scheduled_minutes_today ?? 0) / 60).toFixed(1)}h`}
          </p>
          <p className="text-xs text-ink-secondary">
            {summary?.today_schedule.length ?? 0} calendar blocks
          </p>
        </div>

        <div className="rounded-lg border border-border bg-surface p-4 shadow-[var(--shadow-paper)]">
          <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink-muted">
            Habits today
          </p>
          <p className="mt-1 font-display text-3xl text-ink tabular-nums">
            {loading
              ? "–"
              : `${stats?.habits_completed_today ?? 0}/${stats?.habits_total_active ?? 0}`}
          </p>
          <p className="text-xs text-ink-secondary">Daily consistency</p>
        </div>
      </section>

      {/* Main Two-Column Grid */}
      <div className="reveal reveal-3 grid gap-6 lg:grid-cols-12">
        {/* Left column: Today's Schedule + Upcoming */}
        <div className="lg:col-span-7 space-y-6">
          <section className="rounded-lg border border-border bg-surface shadow-[var(--shadow-paper)] overflow-hidden">
            <div className="flex items-center justify-between border-b border-border px-5 py-3.5">
              <div>
                <h2 className="font-display text-2xl text-ink">Today&apos;s schedule</h2>
              </div>
              <Link
                to="/calendar"
                className="font-mono text-[11px] uppercase tracking-[0.14em] text-accent hover:underline"
              >
                Open calendar
              </Link>
            </div>

            {loading ? (
              <div className="p-5 space-y-2.5">
                <div className="h-10 rounded bg-surface-subtle animate-pulse" />
                <div className="h-10 rounded bg-surface-subtle animate-pulse" />
              </div>
            ) : !summary || summary.today_schedule.length === 0 ? (
              <div className="p-6 text-sm text-ink-secondary flex flex-col items-start gap-3">
                <p>Nothing scheduled on your calendar for today yet.</p>
                <button
                  type="button"
                  onClick={() => setEventModalOpen(true)}
                  className="text-xs font-medium text-accent underline underline-offset-4"
                >
                  Schedule a time block
                </button>
              </div>
            ) : (
              <ul className="divide-y divide-border/80">
                {summary.today_schedule.map((ev) => (
                  <li
                    key={`${ev.id}-${ev.start_time}`}
                    className="flex items-center justify-between gap-3 px-5 py-3"
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <span className="font-mono text-xs text-ink-muted tabular-nums shrink-0">
                        {formatTimeRange(ev.start_time, ev.end_time)}
                      </span>
                      <span className="truncate text-sm font-medium text-ink">
                        {ev.title}
                      </span>
                      {ev.conflicts.length > 0 && (
                        <span
                          title={ev.conflicts.map((c) => c.message).join(" ")}
                          className="inline-flex items-center gap-1 rounded bg-warning-soft px-1.5 py-0.5 text-[10px] font-medium text-warning"
                        >
                          <AlertTriangle className="h-3 w-3" />
                          Conflict
                        </span>
                      )}
                    </div>
                    <span
                      className={`inline-flex items-center gap-1 rounded-sm px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider shrink-0 ${
                        ev.commitment_type === "fixed"
                          ? "bg-accent-soft text-accent"
                          : "bg-surface-subtle text-ink-secondary"
                      }`}
                    >
                      {ev.commitment_type === "fixed" && <Lock className="h-2.5 w-2.5" />}
                      {ev.commitment_type}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* Top 3 Priorities + Overdue */}
          <section className="rounded-lg border border-border bg-surface shadow-[var(--shadow-paper)] overflow-hidden">
            <div className="flex items-center justify-between border-b border-border px-5 py-3.5">
              <h2 className="font-display text-2xl text-ink">Top priorities</h2>
              <Link
                to="/tasks"
                className="font-mono text-[11px] uppercase tracking-[0.14em] text-accent hover:underline"
              >
                All tasks
              </Link>
            </div>

            {loading ? (
              <div className="p-5 space-y-2">
                <div className="h-9 rounded bg-surface-subtle animate-pulse" />
              </div>
            ) : !summary || summary.top_priorities.length === 0 ? (
              <div className="p-6 text-sm text-ink-secondary space-y-2">
                <p>No open tasks right now. Add what matters next.</p>
                <button
                  type="button"
                  onClick={() => setTaskModalOpen(true)}
                  className="text-xs font-medium text-accent underline underline-offset-4"
                >
                  Create your first task
                </button>
              </div>
            ) : (
              <ul className="divide-y divide-border/80">
                {summary.top_priorities.map((task) => (
                  <li
                    key={task.id}
                    className="flex items-center justify-between gap-3 px-5 py-3 hover:bg-canvas/50"
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <button
                        type="button"
                        onClick={() => void handleCompleteTask(task.id)}
                        className="text-ink-muted hover:text-accent transition-colors shrink-0"
                        aria-label={`Complete ${task.title}`}
                      >
                        <Circle className="h-4 w-4" />
                      </button>
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-ink">
                          {task.title}
                        </p>
                        {task.due_date && (
                          <p className="font-mono text-[11px] text-ink-muted">
                            Due {task.due_date}
                          </p>
                        )}
                      </div>
                    </div>
                    <span
                      className={`rounded-sm px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider shrink-0 ${
                        PRIORITY_BADGE[task.priority] ?? "bg-surface-subtle text-ink-secondary"
                      }`}
                    >
                      {task.priority}
                    </span>
                  </li>
                ))}
              </ul>
            )}

            {summary && summary.overdue_tasks.length > 0 && (
              <div className="border-t border-danger/20 bg-danger-soft/60 px-5 py-3 space-y-1.5">
                <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-danger">
                  Overdue ({summary.overdue_tasks.length})
                </p>
                {summary.overdue_tasks.slice(0, 3).map((t) => (
                  <div
                    key={t.id}
                    className="flex items-center justify-between text-xs text-ink"
                  >
                    <span className="truncate">{t.title}</span>
                    <span className="font-mono text-danger shrink-0">
                      {t.due_date}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Upcoming Events */}
          <section className="rounded-lg border border-border bg-surface shadow-[var(--shadow-paper)] overflow-hidden">
            <div className="border-b border-border px-5 py-3.5">
              <h2 className="font-display text-2xl text-ink">Upcoming (next 7 days)</h2>
            </div>
            {!summary || summary.upcoming_events.length === 0 ? (
              <p className="p-5 text-sm text-ink-muted">
                No upcoming commitments scheduled in the next 7 days.
              </p>
            ) : (
              <ul className="divide-y divide-border/80">
                {summary.upcoming_events.map((ev) => (
                  <li
                    key={`${ev.id}-${ev.start_time}`}
                    className="flex items-center justify-between gap-3 px-5 py-2.5 text-sm"
                  >
                    <span className="truncate font-medium text-ink">{ev.title}</span>
                    <span className="font-mono text-xs text-ink-muted shrink-0">
                      {formatShortDay(ev.start_time)} ·{" "}
                      {formatTimeRange(ev.start_time, ev.end_time)}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>

        {/* Right column: Habits + Goals + Projects */}
        <div className="lg:col-span-5 space-y-6">
          {/* Habits */}
          <section className="rounded-lg border border-border bg-surface shadow-[var(--shadow-paper)] overflow-hidden">
            <div className="flex items-center justify-between border-b border-border px-5 py-3.5">
              <h2 className="font-display text-2xl text-ink">Habits</h2>
              <Link
                to="/life-areas"
                className="font-mono text-[11px] uppercase tracking-[0.14em] text-accent hover:underline"
              >
                Manage
              </Link>
            </div>
            {!summary || summary.habits.length === 0 ? (
              <p className="p-5 text-sm text-ink-muted">
                No active habits yet. Add habits inside Life Areas.
              </p>
            ) : (
              <ul className="divide-y divide-border/80">
                {summary.habits.map((habit) => (
                  <li
                    key={habit.id}
                    className="flex items-center justify-between gap-3 px-5 py-3"
                  >
                    <button
                      type="button"
                      onClick={() =>
                        void handleToggleHabit(habit.id, habit.completed_today)
                      }
                      className="flex items-center gap-3 text-left min-w-0"
                    >
                      {habit.completed_today ? (
                        <CheckCircle2 className="h-4 w-4 text-success shrink-0" />
                      ) : (
                        <Circle className="h-4 w-4 text-ink-muted shrink-0" />
                      )}
                      <span
                        className={`truncate text-sm font-medium ${
                          habit.completed_today ? "line-through text-ink-muted" : "text-ink"
                        }`}
                      >
                        {habit.name}
                      </span>
                    </button>
                    <span className="font-mono text-[11px] text-ink-muted shrink-0">
                      {habit.streak_days}d streak
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* Goals Progress */}
          <section className="rounded-lg border border-border bg-surface shadow-[var(--shadow-paper)] overflow-hidden">
            <div className="flex items-center justify-between border-b border-border px-5 py-3.5">
              <h2 className="font-display text-2xl text-ink">Goal progress</h2>
              <Link
                to="/projects"
                className="font-mono text-[11px] uppercase tracking-[0.14em] text-accent hover:underline"
              >
                Goals &amp; Projects
              </Link>
            </div>
            {!summary || summary.goals.length === 0 ? (
              <p className="p-5 text-sm text-ink-muted">
                No active goals yet. Connect a goal to your projects and tasks.
              </p>
            ) : (
              <div className="divide-y divide-border/80">
                {summary.goals.map((goal) => (
                  <div key={goal.id} className="px-5 py-3.5 space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <p className="truncate text-sm font-medium text-ink">{goal.title}</p>
                      <span className="font-mono text-xs text-ink-secondary tabular-nums">
                        {goal.progress_percent}%
                      </span>
                    </div>
                    <div className="h-1.5 w-full rounded-full bg-surface-subtle overflow-hidden">
                      <div
                        className="h-full bg-accent transition-all"
                        style={{ width: `${goal.progress_percent}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* Projects Progress */}
          <section className="rounded-lg border border-border bg-surface shadow-[var(--shadow-paper)] overflow-hidden">
            <div className="border-b border-border px-5 py-3.5">
              <h2 className="font-display text-2xl text-ink">Active projects</h2>
            </div>
            {!summary || summary.projects.length === 0 ? (
              <p className="p-5 text-sm text-ink-muted">
                No projects created yet.
              </p>
            ) : (
              <div className="divide-y divide-border/80">
                {summary.projects.map((proj) => (
                  <div key={proj.id} className="px-5 py-3.5 space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <p className="truncate text-sm font-medium text-ink">{proj.name}</p>
                      <span className="font-mono text-xs text-ink-secondary tabular-nums">
                        {proj.completed_task_count}/{proj.task_count} tasks
                      </span>
                    </div>
                    <div className="h-1.5 w-full rounded-full bg-surface-subtle overflow-hidden">
                      <div
                        className="h-full bg-signal transition-all"
                        style={{ width: `${proj.progress_percent}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>

      <QuickTaskModal
        open={taskModalOpen}
        lifeAreas={lifeAreas}
        projects={summary?.projects ?? []}
        onClose={() => setTaskModalOpen(false)}
        onCreated={() => {
          pushToast("success", "Task created.");
          void loadData();
        }}
      />

      <QuickEventModal
        open={eventModalOpen}
        tasks={summary?.pending_tasks ?? []}
        lifeAreas={lifeAreas}
        onClose={() => setEventModalOpen(false)}
        onCreated={() => {
          pushToast("success", "Event added to calendar.");
          void loadData();
        }}
      />

      <ToastStack
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
      <span className="sr-only">
        <Check className="h-0 w-0" />
      </span>
    </div>
  );
}
