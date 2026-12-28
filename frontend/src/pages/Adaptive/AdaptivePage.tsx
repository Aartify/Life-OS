import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  ArrowRight,
  Check,
  Clock,
  History,
  SlidersHorizontal,
  X,
} from "lucide-react";
import { ToastStack, type ToastMessage } from "../../components/Toast";
import { api, ApiError } from "../../services/api";
import type {
  AdaptationEvent,
  AdaptationEventType,
  ScheduleProposal,
  Task,
} from "../../types/api";

function defaultTimeWindow(): { date: string; start: string; end: string } {
  const now = new Date();
  const yyyy = now.getFullYear();
  const mm = String(now.getMonth() + 1).padStart(2, "0");
  const dd = String(now.getDate()).padStart(2, "0");
  const sh = String(now.getHours()).padStart(2, "0");
  const eh = String(Math.min(23, now.getHours() + 2)).padStart(2, "0");
  return { date: `${yyyy}-${mm}-${dd}`, start: `${sh}:00`, end: `${eh}:00` };
}

function fmtDateTime(iso: string | null): string {
  if (!iso) return "Unscheduled";
  return new Intl.DateTimeFormat(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(new Date(iso));
}

export function AdaptivePage() {
  const defaults = defaultTimeWindow();
  const [proposals, setProposals] = useState<ScheduleProposal[]>([]);
  const [events, setEvents] = useState<AdaptationEvent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);

  const [eventType, setEventType] = useState<AdaptationEventType>("user_unavailable");
  const [title, setTitle] = useState("Rest & recovery");
  const [dateStr, setDateStr] = useState(defaults.date);
  const [startTime, setStartTime] = useState(defaults.start);
  const [endTime, setEndTime] = useState(defaults.end);
  const [taskId, setTaskId] = useState("");
  const [extraMinutes, setExtraMinutes] = useState("45");
  const [newDueDate, setNewDueDate] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // Per-proposal change selection + rejection reason
  const [selectedChanges, setSelectedChanges] = useState<Record<string, Set<string>>>({});
  const [rejectReasons, setRejectReasons] = useState<Record<string, string>>({});
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const pushToast = (kind: "success" | "error", text: string) => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((prev) => [...prev, { id, kind, text }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 4000);
  };

  const loadAll = useCallback(async () => {
    try {
      const [propList, evList, taskList] = await Promise.all([
        api.listProposals(),
        api.listAdaptationEvents(),
        api.listTasks(),
      ]);
      setProposals(propList);
      setEvents(evList);
      setTasks(taskList);

      const nextSelected: Record<string, Set<string>> = {};
      for (const p of propList) {
        if (p.status === "pending") {
          nextSelected[p.id] = new Set(p.changes.map((c) => c.id));
        }
      }
      setSelectedChanges(nextSelected);
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Failed to load adaptive engine.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const needsWindow =
    eventType === "user_unavailable" || eventType === "new_commitment";
  const needsTask =
    eventType === "missed_task" ||
    eventType === "duration_overrun" ||
    eventType === "deadline_changed";

  const handleTrigger = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const startIso = needsWindow
        ? new Date(`${dateStr}T${startTime}:00`).toISOString()
        : null;
      const endIso = needsWindow
        ? new Date(`${dateStr}T${endTime}:00`).toISOString()
        : null;

      const res = await api.triggerAdaptation({
        event_type: eventType,
        title: title.trim() || undefined,
        task_id: needsTask && taskId ? taskId : null,
        start_time: startIso,
        end_time: endIso,
        extra_minutes: eventType === "duration_overrun" ? Number(extraMinutes) : null,
        new_due_date: eventType === "deadline_changed" && newDueDate ? newDueDate : null,
        horizon_days: 5,
      });

      pushToast("success", res.message);
      await loadAll();
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not run adaptation.");
    } finally {
      setSubmitting(false);
    }
  };

  const toggleChange = (proposalId: string, changeId: string) => {
    setSelectedChanges((prev) => {
      const current = new Set(prev[proposalId] ?? []);
      if (current.has(changeId)) {
        current.delete(changeId);
      } else {
        current.add(changeId);
      }
      return { ...prev, [proposalId]: current };
    });
  };

  const handleApprove = async (proposal: ScheduleProposal) => {
    const selected = Array.from(selectedChanges[proposal.id] ?? []);
    if (selected.length === 0) {
      pushToast("error", "Select at least one change to apply, or reject the proposal.");
      return;
    }
    try {
      await api.approveProposal(proposal.id, selected);
      pushToast("success", "Approved schedule changes applied.");
      await loadAll();
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not approve proposal.");
    }
  };

  const handleReject = async (proposalId: string) => {
    try {
      await api.rejectProposal(proposalId, rejectReasons[proposalId]);
      pushToast("success", "Proposal rejected. Your existing schedule remains untouched.");
      await loadAll();
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not reject proposal.");
    }
  };

  const pendingProposals = proposals.filter((p) => p.status === "pending");
  const reviewedProposals = proposals.filter((p) => p.status !== "pending");

  return (
    <div className="space-y-8">
      <header className="reveal reveal-1 border-b border-border pb-6 space-y-1.5">
        <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-signal">
          Deterministic constraint &amp; priority engine
        </p>
        <h1 className="font-display text-4xl sm:text-5xl text-ink">
          Adaptive <span className="italic">Planner</span>
        </h1>
        <p className="text-[15px] text-ink-secondary max-w-2xl">
          When your energy, deadlines, or commitments change, LifeOS calculates
          affected tasks and proposes a realistic schedule—never modifying fixed
          commitments or applying changes without your approval.
        </p>
      </header>

      {/* Trigger Form */}
      <section className="reveal reveal-2 rounded-lg border border-border bg-surface p-6 shadow-[var(--shadow-paper)] space-y-4">
        <div className="flex items-center gap-2">
          <SlidersHorizontal className="h-4 w-4 text-accent" />
          <h2 className="font-display text-2xl text-ink">Report a schedule change</h2>
        </div>

        <form onSubmit={handleTrigger} className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                What changed?
              </label>
              <select
                value={eventType}
                onChange={(e) => {
                  const next = e.target.value as AdaptationEventType;
                  setEventType(next);
                  if (next === "user_unavailable") setTitle("Rest & recovery");
                  else if (next === "new_commitment") setTitle("Unexpected meeting / assignment");
                  else if (next === "manual_replan") setTitle("Rebalance open schedule");
                  else setTitle("");
                }}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink"
              >
                <option value="user_unavailable">Need rest / unavailable time</option>
                <option value="new_commitment">Unexpected new commitment</option>
                <option value="missed_task">Missed an unfinished task</option>
                <option value="duration_overrun">Task took longer than estimated</option>
                <option value="deadline_changed">Task deadline changed</option>
                <option value="manual_replan">Rebalance all open tasks</option>
              </select>
            </div>

            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                Label
              </label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Describe the change..."
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink outline-none focus:border-accent"
              />
            </div>
          </div>

          {needsWindow && (
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="space-y-1">
                <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                  Date
                </label>
                <input
                  type="date"
                  required
                  value={dateStr}
                  onChange={(e) => setDateStr(e.target.value)}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-xs text-ink"
                />
              </div>
              <div className="space-y-1">
                <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                  From
                </label>
                <input
                  type="time"
                  required
                  value={startTime}
                  onChange={(e) => setStartTime(e.target.value)}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-xs text-ink"
                />
              </div>
              <div className="space-y-1">
                <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                  Until
                </label>
                <input
                  type="time"
                  required
                  value={endTime}
                  onChange={(e) => setEndTime(e.target.value)}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-xs text-ink"
                />
              </div>
            </div>
          )}

          {needsTask && (
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="space-y-1">
                <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                  Affected task
                </label>
                <select
                  value={taskId}
                  onChange={(e) => setTaskId(e.target.value)}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink"
                >
                  <option value="">Select task...</option>
                  {tasks
                    .filter((t) => t.status !== "completed" && t.status !== "cancelled")
                    .map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.title}
                      </option>
                    ))}
                </select>
              </div>
              {eventType === "duration_overrun" && (
                <div className="space-y-1">
                  <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                    Extra minutes needed
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={720}
                    value={extraMinutes}
                    onChange={(e) => setExtraMinutes(e.target.value)}
                    className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 font-mono text-sm text-ink"
                  />
                </div>
              )}
              {eventType === "deadline_changed" && (
                <div className="space-y-1">
                  <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                    New due date
                  </label>
                  <input
                    type="date"
                    value={newDueDate}
                    onChange={(e) => setNewDueDate(e.target.value)}
                    className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 font-mono text-xs text-ink"
                  />
                </div>
              )}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 rounded-md bg-accent px-4 py-2 text-sm font-medium text-[#fffdf9] hover:bg-accent-hover disabled:opacity-60"
          >
            <Clock className="h-4 w-4" />
            <span>{submitting ? "Analyzing impact..." : "Generate schedule proposal"}</span>
          </button>
        </form>
      </section>

      {/* Pending Proposals */}
      <section className="reveal reveal-3 space-y-4">
        <h2 className="font-display text-3xl text-ink">
          Pending proposals ({pendingProposals.length})
        </h2>

        {loading ? (
          <div className="h-24 rounded-lg bg-surface-subtle animate-pulse" />
        ) : pendingProposals.length === 0 ? (
          <p className="rounded-lg border border-dashed border-border-strong p-6 text-sm text-ink-muted">
            No pending schedule proposals. Trigger a change above whenever life shifts.
          </p>
        ) : (
          pendingProposals.map((proposal) => {
            const chosen = selectedChanges[proposal.id] ?? new Set<string>();
            return (
              <div
                key={proposal.id}
                className="rounded-lg border border-accent/30 bg-surface p-6 shadow-[var(--shadow-paper)] space-y-5"
              >
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border/80 pb-4">
                  <div className="space-y-1">
                    <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-signal">
                      Awaiting your approval · Plan score {proposal.score}
                    </span>
                    <h3 className="font-display text-2xl text-ink">{proposal.summary}</h3>
                    <p className="text-sm text-ink-secondary leading-relaxed">
                      {proposal.reasoning}
                    </p>
                  </div>
                </div>

                <div className="space-y-2.5">
                  {proposal.changes.map((ch) => (
                    <label
                      key={ch.id}
                      className="flex items-start gap-3 rounded-md border border-border bg-canvas/60 p-3.5 cursor-pointer hover:border-border-strong"
                    >
                      <input
                        type="checkbox"
                        checked={chosen.has(ch.id)}
                        onChange={() => toggleChange(proposal.id, ch.id)}
                        className="mt-1"
                      />
                      <div className="flex-1 min-w-0 space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded-sm bg-accent-soft px-2 py-0.5 font-mono text-[10px] uppercase text-accent">
                            {ch.change_type.replace("_", " ")}
                          </span>
                          <span className="text-sm font-semibold text-ink">{ch.title}</span>
                        </div>
                        <div className="flex flex-wrap items-center gap-2 font-mono text-xs text-ink-secondary">
                          {ch.original_start && (
                            <>
                              <span className="line-through text-ink-muted">
                                {fmtDateTime(ch.original_start)}
                              </span>
                              <ArrowRight className="h-3 w-3 text-ink-muted" />
                            </>
                          )}
                          <span className="text-ink font-medium">
                            {ch.proposed_start
                              ? `${fmtDateTime(ch.proposed_start)} – ${
                                  ch.proposed_end ? fmtDateTime(ch.proposed_end).split(" ").pop() : ""
                                }`
                              : "Deferred"}
                          </span>
                        </div>
                        <p className="text-xs text-ink-secondary">{ch.reason}</p>
                      </div>
                    </label>
                  ))}
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border/80 pt-4">
                  <input
                    type="text"
                    value={rejectReasons[proposal.id] ?? ""}
                    onChange={(e) =>
                      setRejectReasons((prev) => ({
                        ...prev,
                        [proposal.id]: e.target.value,
                      }))
                    }
                    placeholder="Optional feedback if rejecting..."
                    className="flex-1 min-w-[200px] rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-xs text-ink outline-none focus:border-accent"
                  />
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => void handleReject(proposal.id)}
                      className="inline-flex items-center gap-1.5 rounded-md border border-danger/35 px-3.5 py-2 text-xs font-medium text-danger hover:bg-danger-soft"
                    >
                      <X className="h-3.5 w-3.5" />
                      <span>Reject</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleApprove(proposal)}
                      className="inline-flex items-center gap-1.5 rounded-md bg-accent px-4 py-2 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover"
                    >
                      <Check className="h-3.5 w-3.5" />
                      <span>
                        Approve ({chosen.size}/{proposal.changes.length})
                      </span>
                    </button>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </section>

      {/* Adaptation History */}
      <section className="reveal reveal-4 rounded-lg border border-border bg-surface shadow-[var(--shadow-paper)] overflow-hidden">
        <div className="flex items-center gap-2 border-b border-border px-5 py-3.5">
          <History className="h-4 w-4 text-ink-muted" />
          <h2 className="font-display text-2xl text-ink">Adaptation history</h2>
        </div>

        {events.length === 0 && reviewedProposals.length === 0 ? (
          <p className="p-5 text-sm text-ink-muted">No adaptation events recorded yet.</p>
        ) : (
          <ul className="divide-y divide-border/80">
            {events.map((ev) => {
              const linked = reviewedProposals.find(
                (p) => p.adaptation_event_id === ev.id,
              );
              return (
                <li key={ev.id} className="px-5 py-3.5 space-y-1">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-medium text-ink">{ev.title}</span>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-[10px] uppercase text-ink-muted">
                        {ev.event_type.replace("_", " ")}
                      </span>
                      <span
                        className={`rounded-sm px-2 py-0.5 font-mono text-[10px] uppercase ${
                          linked?.status === "approved" || linked?.status === "partially_approved"
                            ? "bg-success-soft text-success"
                            : linked?.status === "rejected"
                              ? "bg-danger-soft text-danger"
                              : "bg-surface-subtle text-ink-muted"
                        }`}
                      >
                        {linked ? linked.status.replace("_", " ") : ev.status}
                      </span>
                    </div>
                  </div>
                  <p className="text-xs text-ink-secondary">
                    {ev.impact_summary.summary || ev.description}
                  </p>
                  {linked?.rejection_reason && (
                    <p className="text-xs text-danger">
                      Rejection note: {linked.rejection_reason}
                    </p>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </section>

      <ToastStack
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  );
}
