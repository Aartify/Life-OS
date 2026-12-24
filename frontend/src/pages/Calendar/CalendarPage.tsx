import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  AlertTriangle,
  ChevronLeft,
  ChevronRight,
  Lock,
  Plus,
  Trash2,
  X,
} from "lucide-react";
import { QuickEventModal } from "../../components/QuickModals";
import { ToastStack, type ToastMessage } from "../../components/Toast";
import { api, ApiError } from "../../services/api";
import type {
  CalendarEvent,
  CommitmentType,
  LifeArea,
  Task,
  UserPreferences,
} from "../../types/api";

type ViewMode = "day" | "week" | "month";

function startOfDay(d: Date): Date {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate());
}

function addDays(d: Date, days: number): Date {
  const next = new Date(d);
  next.setDate(next.getDate() + days);
  return next;
}

function startOfWeek(d: Date, weekStartsOn: "monday" | "sunday"): Date {
  const day = startOfDay(d);
  const dow = day.getDay();
  const offset = weekStartsOn === "monday" ? (dow === 0 ? 6 : dow - 1) : dow;
  return addDays(day, -offset);
}

function formatDateKey(d: Date): string {
  const yyyy = d.getFullYear();
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const dd = String(d.getDate()).padStart(2, "0");
  return `${yyyy}-${mm}-${dd}`;
}

function formatHHMM(iso: string): string {
  return new Intl.DateTimeFormat(undefined, {
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(new Date(iso));
}

export function CalendarPage() {
  const [view, setView] = useState<ViewMode>("week");
  const [anchorDate, setAnchorDate] = useState<Date>(() => startOfDay(new Date()));
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [lifeAreas, setLifeAreas] = useState<LifeArea[]>([]);
  const [prefs, setPrefs] = useState<UserPreferences | null>(null);
  const [loading, setLoading] = useState(true);

  const [createOpen, setCreateOpen] = useState(false);
  const [createDate, setCreateDate] = useState<string | null>(null);

  // Edit / Reschedule modal
  const [editing, setEditing] = useState<CalendarEvent | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [editDate, setEditDate] = useState("");
  const [editStart, setEditStart] = useState("");
  const [editEnd, setEditEnd] = useState("");
  const [editType, setEditType] = useState<CommitmentType>("flexible");
  const [confirmFixedMove, setConfirmFixedMove] = useState(false);
  const [editError, setEditError] = useState<string | null>(null);

  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const pushToast = (kind: "success" | "error", text: string) => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((prev) => [...prev, { id, kind, text }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 3500);
  };

  const weekStartsOn = prefs?.week_starts_on ?? "monday";

  const { rangeStart, rangeEnd } = useMemo(() => {
    if (view === "day") {
      const s = startOfDay(anchorDate);
      return { rangeStart: s, rangeEnd: addDays(s, 1) };
    }
    if (view === "week") {
      const s = startOfWeek(anchorDate, weekStartsOn);
      return { rangeStart: s, rangeEnd: addDays(s, 7) };
    }
    const firstOfMonth = new Date(anchorDate.getFullYear(), anchorDate.getMonth(), 1);
    const gridStart = startOfWeek(firstOfMonth, weekStartsOn);
    return { rangeStart: gridStart, rangeEnd: addDays(gridStart, 42) };
  }, [anchorDate, view, weekStartsOn]);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [evList, taskList, areaList, prefRes] = await Promise.all([
        api.listCalendarEvents(rangeStart.toISOString(), rangeEnd.toISOString()),
        api.listTasks(),
        api.listLifeAreas(),
        api.getPreferences(),
      ]);
      setEvents(evList);
      setTasks(taskList);
      setLifeAreas(areaList);
      setPrefs(prefRes);
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Failed to load calendar.");
    } finally {
      setLoading(false);
    }
  }, [rangeStart, rangeEnd]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const stepPeriod = (dir: -1 | 1) => {
    if (view === "day") {
      setAnchorDate((d) => addDays(d, dir));
    } else if (view === "week") {
      setAnchorDate((d) => addDays(d, dir * 7));
    } else {
      setAnchorDate((d) => new Date(d.getFullYear(), d.getMonth() + dir, 1));
    }
  };

  const openEdit = (ev: CalendarEvent) => {
    const startDt = new Date(ev.start_time);
    const endDt = new Date(ev.end_time);
    setEditing(ev);
    setEditTitle(ev.title);
    setEditDate(formatDateKey(startDt));
    setEditStart(
      `${String(startDt.getHours()).padStart(2, "0")}:${String(startDt.getMinutes()).padStart(2, "0")}`,
    );
    setEditEnd(
      `${String(endDt.getHours()).padStart(2, "0")}:${String(endDt.getMinutes()).padStart(2, "0")}`,
    );
    setEditType(ev.commitment_type);
    setConfirmFixedMove(false);
    setEditError(null);
  };

  const handleSaveEdit = async (e: FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    setEditError(null);
    const targetId = editing.source_event_id ?? editing.id;
    const startIso = new Date(`${editDate}T${editStart}:00`).toISOString();
    const endIso = new Date(`${editDate}T${editEnd}:00`).toISOString();

    try {
      await api.updateCalendarEvent(targetId, {
        title: editTitle,
        start_time: startIso,
        end_time: endIso,
        commitment_type: editType,
        confirm_fixed_move: confirmFixedMove,
      });
      setEditing(null);
      pushToast("success", "Calendar event updated.");
      await loadData();
    } catch (err) {
      setEditError(err instanceof ApiError ? err.detail : "Could not update event.");
    }
  };

  const eventsByDay = useMemo(() => {
    const map = new Map<string, CalendarEvent[]>();
    for (const ev of events) {
      const key = formatDateKey(new Date(ev.start_time));
      const existing = map.get(key) ?? [];
      existing.push(ev);
      map.set(key, existing);
    }
    return map;
  }, [events]);

  const headingLabel = useMemo(() => {
    if (view === "day") {
      return new Intl.DateTimeFormat(undefined, {
        weekday: "long",
        month: "long",
        day: "numeric",
        year: "numeric",
      }).format(anchorDate);
    }
    if (view === "week") {
      const end = addDays(rangeEnd, -1);
      return `${new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric" }).format(
        rangeStart,
      )} – ${new Intl.DateTimeFormat(undefined, {
        month: "short",
        day: "numeric",
        year: "numeric",
      }).format(end)}`;
    }
    return new Intl.DateTimeFormat(undefined, {
      month: "long",
      year: "numeric",
    }).format(anchorDate);
  }, [anchorDate, rangeStart, rangeEnd, view]);

  const weekDays = useMemo(
    () => Array.from({ length: 7 }, (_, i) => addDays(rangeStart, i)),
    [rangeStart],
  );

  const monthCells = useMemo(
    () => Array.from({ length: 42 }, (_, i) => addDays(rangeStart, i)),
    [rangeStart],
  );

  const todayKey = formatDateKey(new Date());

  return (
    <div className="space-y-6">
      <header className="reveal reveal-1 border-b border-border pb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-1.5">
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-signal">
            Fixed &amp; flexible time blocks
          </p>
          <h1 className="font-display text-4xl sm:text-5xl text-ink">Calendar</h1>
          <p className="text-sm text-ink-secondary">{headingLabel}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div className="inline-flex rounded-md border border-border-strong bg-surface p-0.5">
            {(["day", "week", "month"] as ViewMode[]).map((mode) => (
              <button
                key={mode}
                type="button"
                onClick={() => setView(mode)}
                className={`rounded px-3 py-1 text-xs font-medium capitalize transition-colors ${
                  view === mode
                    ? "bg-accent text-[#fffdf9]"
                    : "text-ink-secondary hover:text-ink"
                }`}
              >
                {mode}
              </button>
            ))}
          </div>

          <div className="inline-flex items-center rounded-md border border-border-strong bg-surface">
            <button
              type="button"
              onClick={() => stepPeriod(-1)}
              className="p-2 text-ink-secondary hover:text-ink"
              aria-label="Previous period"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => setAnchorDate(startOfDay(new Date()))}
              className="px-2.5 py-1 text-xs font-medium text-ink hover:text-accent"
            >
              Today
            </button>
            <button
              type="button"
              onClick={() => stepPeriod(1)}
              className="p-2 text-ink-secondary hover:text-ink"
              aria-label="Next period"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>

          <button
            type="button"
            onClick={() => {
              setCreateDate(formatDateKey(anchorDate));
              setCreateOpen(true);
            }}
            className="inline-flex items-center gap-1.5 rounded-md bg-accent px-3.5 py-2 text-sm font-medium text-[#fffdf9] hover:bg-accent-hover"
          >
            <Plus className="h-4 w-4" />
            <span>Schedule</span>
          </button>
        </div>
      </header>

      {/* DAY VIEW */}
      {view === "day" && (
        <section className="reveal reveal-2 rounded-lg border border-border bg-surface shadow-[var(--shadow-paper)] overflow-hidden">
          {loading ? (
            <div className="p-6 h-40 animate-pulse bg-surface-subtle/50" />
          ) : (eventsByDay.get(formatDateKey(anchorDate)) ?? []).length === 0 ? (
            <div className="p-8 text-center space-y-3">
              <p className="text-sm text-ink-secondary">
                No events scheduled for {formatDateKey(anchorDate)}.
              </p>
              <button
                type="button"
                onClick={() => {
                  setCreateDate(formatDateKey(anchorDate));
                  setCreateOpen(true);
                }}
                className="rounded-md bg-accent px-3.5 py-2 text-xs font-medium text-[#fffdf9]"
              >
                Add event or time block
              </button>
            </div>
          ) : (
            <ul className="divide-y divide-border/80">
              {(eventsByDay.get(formatDateKey(anchorDate)) ?? []).map((ev) => (
                <li
                  key={`${ev.id}-${ev.start_time}`}
                  className="flex flex-wrap items-center justify-between gap-3 px-5 py-4 hover:bg-canvas/50"
                >
                  <button
                    type="button"
                    onClick={() => openEdit(ev)}
                    className="flex items-start gap-4 text-left flex-1 min-w-0"
                  >
                    <span className="font-mono text-xs text-ink-muted tabular-nums pt-0.5 shrink-0">
                      {formatHHMM(ev.start_time)} – {formatHHMM(ev.end_time)}
                    </span>
                    <div className="min-w-0 space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-sm text-ink">{ev.title}</span>
                        {ev.commitment_type === "fixed" && (
                          <span className="inline-flex items-center gap-1 rounded-sm bg-accent-soft px-2 py-0.5 font-mono text-[10px] uppercase text-accent">
                            <Lock className="h-2.5 w-2.5" /> Fixed
                          </span>
                        )}
                        {ev.recurrence_rule !== "none" && (
                          <span className="font-mono text-[10px] text-ink-muted">
                            ({ev.recurrence_rule})
                          </span>
                        )}
                      </div>
                      {ev.conflicts.length > 0 && (
                        <p className="inline-flex items-center gap-1 text-xs text-warning">
                          <AlertTriangle className="h-3.5 w-3.5" />
                          {ev.conflicts.map((c) => c.message).join(" ")}
                        </p>
                      )}
                    </div>
                  </button>

                  <button
                    type="button"
                    onClick={async () => {
                      await api.deleteCalendarEvent(ev.source_event_id ?? ev.id);
                      pushToast("success", "Event deleted.");
                      await loadData();
                    }}
                    className="rounded p-1.5 text-ink-muted hover:bg-danger-soft hover:text-danger"
                    aria-label={`Delete ${ev.title}`}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {/* WEEK VIEW */}
      {view === "week" && (
        <section className="reveal reveal-2 grid gap-3 sm:grid-cols-2 lg:grid-cols-7">
          {weekDays.map((day) => {
            const key = formatDateKey(day);
            const dayEvents = eventsByDay.get(key) ?? [];
            const isToday = key === todayKey;
            return (
              <div
                key={key}
                className={`rounded-lg border bg-surface p-3 shadow-[var(--shadow-paper)] flex flex-col gap-2.5 min-h-[220px] ${
                  isToday ? "border-accent ring-1 ring-accent/20" : "border-border"
                }`}
              >
                <div className="flex items-center justify-between border-b border-border/70 pb-2">
                  <div>
                    <p className="font-mono text-[10px] uppercase tracking-wider text-ink-muted">
                      {new Intl.DateTimeFormat(undefined, { weekday: "short" }).format(day)}
                    </p>
                    <p
                      className={`font-display text-2xl leading-none ${
                        isToday ? "text-accent" : "text-ink"
                      }`}
                    >
                      {day.getDate()}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      setCreateDate(key);
                      setCreateOpen(true);
                    }}
                    className="rounded p-1 text-ink-muted hover:bg-surface-subtle hover:text-accent"
                    aria-label={`Add event on ${key}`}
                  >
                    <Plus className="h-3.5 w-3.5" />
                  </button>
                </div>

                <div className="space-y-1.5 flex-1">
                  {dayEvents.map((ev) => (
                    <button
                      key={`${ev.id}-${ev.start_time}`}
                      type="button"
                      onClick={() => openEdit(ev)}
                      className={`w-full rounded border px-2 py-1.5 text-left transition-colors ${
                        ev.conflicts.length > 0
                          ? "border-warning/40 bg-warning-soft/70"
                          : ev.commitment_type === "fixed"
                            ? "border-accent/25 bg-accent-soft/70"
                            : "border-border bg-canvas/70 hover:border-border-strong"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-1">
                        <span className="font-mono text-[10px] text-ink-muted">
                          {formatHHMM(ev.start_time)}
                        </span>
                        {ev.commitment_type === "fixed" && (
                          <Lock className="h-2.5 w-2.5 text-accent shrink-0" />
                        )}
                      </div>
                      <p className="truncate text-xs font-medium text-ink">{ev.title}</p>
                    </button>
                  ))}
                </div>
              </div>
            );
          })}
        </section>
      )}

      {/* MONTH VIEW */}
      {view === "month" && (
        <section className="reveal reveal-2 rounded-lg border border-border bg-surface shadow-[var(--shadow-paper)] overflow-hidden">
          <div className="grid grid-cols-7 border-b border-border bg-canvas/70">
            {weekDays.map((day) => (
              <div
                key={day.toISOString()}
                className="px-3 py-2 font-mono text-[10px] uppercase tracking-[0.14em] text-ink-muted text-center"
              >
                {new Intl.DateTimeFormat(undefined, { weekday: "short" }).format(day)}
              </div>
            ))}
          </div>

          <div className="grid grid-cols-7 divide-x divide-y divide-border/70">
            {monthCells.map((day) => {
              const key = formatDateKey(day);
              const inMonth = day.getMonth() === anchorDate.getMonth();
              const isToday = key === todayKey;
              const dayEvents = eventsByDay.get(key) ?? [];
              return (
                <div
                  key={key}
                  className={`min-h-[104px] p-2 space-y-1 ${
                    inMonth ? "bg-surface" : "bg-canvas/50 text-ink-muted"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span
                      className={`font-mono text-xs ${
                        isToday
                          ? "rounded bg-accent px-1.5 py-0.5 text-[#fffdf9]"
                          : "text-ink-secondary"
                      }`}
                    >
                      {day.getDate()}
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        setCreateDate(key);
                        setCreateOpen(true);
                      }}
                      className="text-ink-muted hover:text-accent text-xs"
                      aria-label={`Schedule on ${key}`}
                    >
                      +
                    </button>
                  </div>
                  {dayEvents.slice(0, 3).map((ev) => (
                    <button
                      key={`${ev.id}-${ev.start_time}`}
                      type="button"
                      onClick={() => openEdit(ev)}
                      className="block w-full truncate rounded bg-accent-soft/80 px-1.5 py-0.5 text-left text-[11px] font-medium text-accent hover:bg-accent-soft"
                    >
                      {formatHHMM(ev.start_time)} {ev.title}
                    </button>
                  ))}
                  {dayEvents.length > 3 && (
                    <p className="font-mono text-[10px] text-ink-muted">
                      +{dayEvents.length - 3} more
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </section>
      )}

      {/* Edit / Reschedule Modal with Fixed Commitment Protection */}
      {editing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/35 backdrop-blur-[2px] p-4">
          <div className="w-full max-w-md rounded-lg border border-border bg-surface p-6 shadow-[var(--shadow-panel)] space-y-4">
            <div className="flex items-center justify-between border-b border-border/80 pb-3">
              <h2 className="font-display text-2xl text-ink">Edit commitment</h2>
              <button
                type="button"
                onClick={() => setEditing(null)}
                className="rounded p-1 text-ink-muted hover:text-ink"
                aria-label="Close modal"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleSaveEdit} className="space-y-4">
              {editError && (
                <p className="rounded bg-danger-soft px-3 py-2 text-xs text-danger">
                  {editError}
                </p>
              )}

              <div className="space-y-1">
                <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                  Title
                </label>
                <input
                  type="text"
                  required
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink"
                />
              </div>

              <div className="grid gap-2.5 sm:grid-cols-3">
                <input
                  type="date"
                  required
                  value={editDate}
                  onChange={(e) => setEditDate(e.target.value)}
                  className="rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-xs text-ink"
                />
                <input
                  type="time"
                  required
                  value={editStart}
                  onChange={(e) => setEditStart(e.target.value)}
                  className="rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-xs text-ink"
                />
                <input
                  type="time"
                  required
                  value={editEnd}
                  onChange={(e) => setEditEnd(e.target.value)}
                  className="rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-xs text-ink"
                />
              </div>

              <div className="space-y-1">
                <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                  Commitment type
                </label>
                <select
                  value={editType}
                  onChange={(e) => setEditType(e.target.value as CommitmentType)}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 text-sm text-ink"
                >
                  <option value="flexible">Flexible</option>
                  <option value="fixed">Fixed</option>
                </select>
              </div>

              {editing.commitment_type === "fixed" && (
                <label className="flex items-start gap-2 rounded-md border border-warning/30 bg-warning-soft p-3 text-xs text-ink cursor-pointer">
                  <input
                    type="checkbox"
                    checked={confirmFixedMove}
                    onChange={(e) => setConfirmFixedMove(e.target.checked)}
                    className="mt-0.5"
                  />
                  <span>
                    This is a <strong>fixed commitment</strong>. Check to confirm moving its time.
                  </span>
                </label>
              )}

              <div className="flex items-center justify-between pt-2">
                <button
                  type="button"
                  onClick={async () => {
                    await api.deleteCalendarEvent(editing.source_event_id ?? editing.id);
                    setEditing(null);
                    pushToast("success", "Event deleted.");
                    await loadData();
                  }}
                  className="text-xs font-medium text-danger hover:underline"
                >
                  Delete event
                </button>

                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => setEditing(null)}
                    className="rounded-md border border-border-strong px-3.5 py-2 text-xs text-ink-secondary"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="rounded-md bg-accent px-4 py-2 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover"
                  >
                    Save changes
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}

      <QuickEventModal
        open={createOpen}
        tasks={tasks}
        lifeAreas={lifeAreas}
        initialDate={createDate}
        onClose={() => setCreateOpen(false)}
        onCreated={() => {
          pushToast("success", "Event added.");
          void loadData();
        }}
      />

      <ToastStack
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  );
}
