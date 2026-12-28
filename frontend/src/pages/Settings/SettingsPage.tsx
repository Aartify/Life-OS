import { useEffect, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { Plus, Trash2, Save, Sparkles, AlertTriangle, Brain } from "lucide-react";
import { ToastStack, type ToastMessage } from "../../components/Toast";
import { useAuth } from "../../hooks/useAuth";
import { api, ApiError } from "../../services/api";
import type {
  CopilotStatusResponse,
  DayOfWeek,
  MemoryCategory,
  PlanningStyle,
  StructuredMemory,
  UnavailableWindow,
} from "../../types/api";

const DAYS: DayOfWeek[] = [
  "monday",
  "tuesday",
  "wednesday",
  "thursday",
  "friday",
  "saturday",
  "sunday",
];

const COMMON_TIMEZONES = [
  "UTC",
  "Asia/Kolkata",
  "America/New_York",
  "America/Chicago",
  "America/Denver",
  "America/Los_Angeles",
  "Europe/London",
  "Europe/Berlin",
  "Asia/Singapore",
  "Asia/Tokyo",
  "Australia/Sydney",
];

export function SettingsPage() {
  const { user, setUser, logout } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [timezone, setTimezone] = useState("UTC");
  const [workStart, setWorkStart] = useState("09:00");
  const [workEnd, setWorkEnd] = useState("17:00");
  const [dailyFocus, setDailyFocus] = useState(240);
  const [restBuffer, setRestBuffer] = useState(15);
  const [restStart, setRestStart] = useState("21:00");
  const [restEnd, setRestEnd] = useState("07:00");
  const [weekStartsOn, setWeekStartsOn] = useState<"monday" | "sunday">("monday");
  const [planningStyle, setPlanningStyle] = useState<PlanningStyle>("balanced");
  const [windows, setWindows] = useState<UnavailableWindow[]>([]);

  const [copilot, setCopilot] = useState<CopilotStatusResponse | null>(null);
  const [memories, setMemories] = useState<StructuredMemory[]>([]);
  const [memCategory, setMemCategory] = useState<MemoryCategory>("preference");
  const [memKey, setMemKey] = useState("");
  const [memContent, setMemContent] = useState("");
  const [loading, setLoading] = useState(true);
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPrefs, setSavingPrefs] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const pushToast = (kind: "success" | "error", text: string) => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((prev) => [...prev, { id, kind, text }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 4000);
  };

  useEffect(() => {
    let active = true;
    Promise.all([
      api.getPreferences(),
      api.copilotStatus().catch(() => null),
      api.listMemories().catch(() => []),
    ])
      .then(([prefs, copilotRes, memList]) => {
        if (!active) return;
        setTimezone(prefs.timezone);
        setWorkStart(prefs.work_start_time);
        setWorkEnd(prefs.work_end_time);
        setDailyFocus(prefs.daily_focus_minutes);
        setRestBuffer(prefs.rest_buffer_minutes);
        setRestStart(prefs.protected_rest_start ?? "");
        setRestEnd(prefs.protected_rest_end ?? "");
        setWeekStartsOn(prefs.week_starts_on);
        setPlanningStyle(prefs.planning_style);
        setWindows(prefs.unavailable_windows ?? []);
        setCopilot(copilotRes);
        setMemories(memList);
      })
      .catch(() => {
        if (active) pushToast("error", "Could not load preferences.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleSaveProfile = async (event: FormEvent) => {
    event.preventDefault();
    setSavingProfile(true);
    try {
      const updated = await api.updateMe({ full_name: fullName, email });
      setUser(updated);
      pushToast("success", "Profile updated.");
    } catch (err) {
      pushToast(
        "error",
        err instanceof ApiError ? err.detail : "Could not update profile.",
      );
    } finally {
      setSavingProfile(false);
    }
  };

  const handleSavePreferences = async (event: FormEvent) => {
    event.preventDefault();
    setSavingPrefs(true);
    try {
      const updated = await api.updatePreferences({
        timezone,
        work_start_time: workStart,
        work_end_time: workEnd,
        daily_focus_minutes: Number(dailyFocus),
        rest_buffer_minutes: Number(restBuffer),
        protected_rest_start: restStart || null,
        protected_rest_end: restEnd || null,
        week_starts_on: weekStartsOn,
        planning_style: planningStyle,
        unavailable_windows: windows,
      });
      setWindows(updated.unavailable_windows);
      pushToast("success", "Scheduling preferences saved.");
    } catch (err) {
      pushToast(
        "error",
        err instanceof ApiError ? err.detail : "Could not save preferences.",
      );
    } finally {
      setSavingPrefs(false);
    }
  };

  const addWindow = () => {
    setWindows((prev) => [
      ...prev,
      {
        day_of_week: "monday",
        start_time: "07:00",
        end_time: "08:00",
        label: "Exercise",
      },
    ]);
  };

  const updateWindow = (index: number, patch: Partial<UnavailableWindow>) => {
    setWindows((prev) =>
      prev.map((item, idx) => (idx === index ? { ...item, ...patch } : item)),
    );
  };

  const removeWindow = (index: number) => {
    setWindows((prev) => prev.filter((_, idx) => idx !== index));
  };

  const handleDeleteAccount = async () => {
    setDeleting(true);
    try {
      await api.deleteMe();
      await logout();
      navigate("/register", { replace: true });
    } catch (err) {
      pushToast(
        "error",
        err instanceof ApiError ? err.detail : "Could not delete account.",
      );
      setDeleting(false);
    }
  };

  const timezoneOptions = COMMON_TIMEZONES.includes(timezone)
    ? COMMON_TIMEZONES
    : [timezone, ...COMMON_TIMEZONES];

  return (
    <div className="space-y-8 max-w-4xl">
      <header className="reveal reveal-1 border-b border-border pb-6 space-y-2">
        <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-signal">
          System configuration
        </p>
        <h1 className="font-display text-4xl sm:text-5xl text-ink">
          Settings &amp; <span className="italic">boundaries</span>
        </h1>
        <p className="text-[15px] text-ink-secondary">
          These preferences anchor your calendar and the Adaptive Planning Engine
          so LifeOS respects your rest, energy, and fixed routines.
        </p>
      </header>

      {/* Profile */}
      <form
        onSubmit={handleSaveProfile}
        className="reveal reveal-2 rounded-lg border border-border bg-surface p-6 shadow-[var(--shadow-paper)] space-y-5"
      >
        <div className="flex items-center justify-between border-b border-border/70 pb-3">
          <div>
            <h2 className="font-display text-2xl text-ink">Profile</h2>
            <p className="text-xs text-ink-secondary">Your account identity inside LifeOS.</p>
          </div>
          <button
            type="submit"
            disabled={savingProfile}
            className="inline-flex items-center gap-1.5 rounded-md bg-accent px-3.5 py-2 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover disabled:opacity-60 transition-colors"
          >
            <Save className="h-3.5 w-3.5" />
            <span>{savingProfile ? "Saving..." : "Save profile"}</span>
          </button>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <label
              htmlFor="settings-name"
              className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
            >
              Full name
            </label>
            <input
              id="settings-name"
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full rounded-md border border-border-strong bg-surface-elevated px-3.5 py-2 text-sm text-ink outline-none focus:border-accent focus:ring-2 focus:ring-accent/15"
            />
          </div>
          <div className="space-y-1.5">
            <label
              htmlFor="settings-email"
              className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
            >
              Email
            </label>
            <input
              id="settings-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-md border border-border-strong bg-surface-elevated px-3.5 py-2 text-sm text-ink outline-none focus:border-accent focus:ring-2 focus:ring-accent/15"
            />
          </div>
        </div>
      </form>

      {/* Scheduling preferences */}
      <form
        onSubmit={handleSavePreferences}
        className="reveal reveal-3 rounded-lg border border-border bg-surface p-6 shadow-[var(--shadow-paper)] space-y-6"
      >
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border/70 pb-3">
          <div>
            <h2 className="font-display text-2xl text-ink">Planning &amp; availability</h2>
            <p className="text-xs text-ink-secondary">
              Stored in PostgreSQL and used by the Adaptive Engine in Phase 3.
            </p>
          </div>
          <button
            type="submit"
            disabled={savingPrefs || loading}
            className="inline-flex items-center gap-1.5 rounded-md bg-accent px-3.5 py-2 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover disabled:opacity-60 transition-colors"
          >
            <Save className="h-3.5 w-3.5" />
            <span>{savingPrefs ? "Saving..." : "Save preferences"}</span>
          </button>
        </div>

        {loading ? (
          <div className="space-y-3">
            <div className="h-10 w-full animate-pulse rounded bg-surface-subtle" />
            <div className="h-10 w-2/3 animate-pulse rounded bg-surface-subtle" />
          </div>
        ) : (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <div className="space-y-1.5">
                <label
                  htmlFor="pref-timezone"
                  className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
                >
                  Timezone
                </label>
                <select
                  id="pref-timezone"
                  value={timezone}
                  onChange={(e) => setTimezone(e.target.value)}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink outline-none focus:border-accent"
                >
                  {timezoneOptions.map((tz) => (
                    <option key={tz} value={tz}>
                      {tz}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="pref-work-start"
                  className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
                >
                  Day starts
                </label>
                <input
                  id="pref-work-start"
                  type="time"
                  value={workStart}
                  onChange={(e) => setWorkStart(e.target.value)}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 font-mono text-sm text-ink outline-none focus:border-accent"
                />
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="pref-work-end"
                  className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
                >
                  Day ends
                </label>
                <input
                  id="pref-work-end"
                  type="time"
                  value={workEnd}
                  onChange={(e) => setWorkEnd(e.target.value)}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 font-mono text-sm text-ink outline-none focus:border-accent"
                />
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="pref-focus"
                  className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
                >
                  Daily focus target (min)
                </label>
                <input
                  id="pref-focus"
                  type="number"
                  min={30}
                  max={960}
                  step={15}
                  value={dailyFocus}
                  onChange={(e) => setDailyFocus(Number(e.target.value))}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 font-mono text-sm text-ink outline-none focus:border-accent"
                />
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="pref-buffer"
                  className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
                >
                  Buffer between tasks (min)
                </label>
                <input
                  id="pref-buffer"
                  type="number"
                  min={0}
                  max={120}
                  step={5}
                  value={restBuffer}
                  onChange={(e) => setRestBuffer(Number(e.target.value))}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 font-mono text-sm text-ink outline-none focus:border-accent"
                />
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="pref-style"
                  className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
                >
                  Planning style
                </label>
                <select
                  id="pref-style"
                  value={planningStyle}
                  onChange={(e) => setPlanningStyle(e.target.value as PlanningStyle)}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink outline-none focus:border-accent"
                >
                  <option value="balanced">Balanced (steady pace)</option>
                  <option value="focused">Focused (longer deep blocks)</option>
                  <option value="relaxed">Relaxed (extra breathing room)</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="pref-rest-start"
                  className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
                >
                  Protected rest start
                </label>
                <input
                  id="pref-rest-start"
                  type="time"
                  value={restStart}
                  onChange={(e) => setRestStart(e.target.value)}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 font-mono text-sm text-ink outline-none focus:border-accent"
                />
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="pref-rest-end"
                  className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
                >
                  Protected rest end
                </label>
                <input
                  id="pref-rest-end"
                  type="time"
                  value={restEnd}
                  onChange={(e) => setRestEnd(e.target.value)}
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 font-mono text-sm text-ink outline-none focus:border-accent"
                />
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="pref-week"
                  className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary"
                >
                  Week starts on
                </label>
                <select
                  id="pref-week"
                  value={weekStartsOn}
                  onChange={(e) =>
                    setWeekStartsOn(e.target.value as "monday" | "sunday")
                  }
                  className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink outline-none focus:border-accent"
                >
                  <option value="monday">Monday</option>
                  <option value="sunday">Sunday</option>
                </select>
              </div>
            </div>

            {/* Recurring unavailable blocks */}
            <div className="border-t border-border/70 pt-5 space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-semibold text-ink">
                    Recurring unavailable windows
                  </h3>
                  <p className="text-xs text-ink-secondary">
                    Protected slots (e.g., exercise, commute, family time) the scheduler avoids.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={addWindow}
                  className="inline-flex items-center gap-1 rounded-md border border-border-strong bg-surface px-3 py-1.5 text-xs font-medium text-ink hover:border-accent hover:text-accent transition-colors"
                >
                  <Plus className="h-3.5 w-3.5" />
                  <span>Add window</span>
                </button>
              </div>

              {windows.length === 0 ? (
                <p className="rounded-md border border-dashed border-border-strong px-4 py-3 text-xs text-ink-muted">
                  No recurring unavailable windows set yet.
                </p>
              ) : (
                <div className="space-y-2.5">
                  {windows.map((win, idx) => (
                    <div
                      key={`${idx}-${win.day_of_week}`}
                      className="grid gap-2 sm:grid-cols-[130px_115px_115px_1fr_auto] items-center rounded-md border border-border bg-canvas/60 p-2.5"
                    >
                      <select
                        value={win.day_of_week}
                        onChange={(e) =>
                          updateWindow(idx, {
                            day_of_week: e.target.value as DayOfWeek,
                          })
                        }
                        aria-label="Day of week"
                        className="rounded border border-border-strong bg-surface px-2.5 py-1.5 text-xs capitalize text-ink outline-none focus:border-accent"
                      >
                        {DAYS.map((day) => (
                          <option key={day} value={day}>
                            {day}
                          </option>
                        ))}
                      </select>
                      <input
                        type="time"
                        value={win.start_time}
                        onChange={(e) =>
                          updateWindow(idx, { start_time: e.target.value })
                        }
                        aria-label="Start time"
                        className="rounded border border-border-strong bg-surface px-2.5 py-1.5 font-mono text-xs text-ink outline-none focus:border-accent"
                      />
                      <input
                        type="time"
                        value={win.end_time}
                        onChange={(e) =>
                          updateWindow(idx, { end_time: e.target.value })
                        }
                        aria-label="End time"
                        className="rounded border border-border-strong bg-surface px-2.5 py-1.5 font-mono text-xs text-ink outline-none focus:border-accent"
                      />
                      <input
                        type="text"
                        value={win.label}
                        onChange={(e) => updateWindow(idx, { label: e.target.value })}
                        placeholder="Label (e.g. Exercise)"
                        aria-label="Window label"
                        className="rounded border border-border-strong bg-surface px-2.5 py-1.5 text-xs text-ink outline-none focus:border-accent"
                      />
                      <button
                        type="button"
                        onClick={() => removeWindow(idx)}
                        className="justify-self-end rounded p-1.5 text-ink-muted hover:bg-danger-soft hover:text-danger transition-colors"
                        aria-label="Remove window"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        )}
      </form>

      {/* AI Copilot Status */}
      <section className="reveal reveal-4 rounded-lg border border-border bg-surface p-6 shadow-[var(--shadow-paper)] space-y-2">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-signal" />
            <h2 className="font-display text-2xl text-ink">AI Copilot provider</h2>
          </div>
          <span
            className={`rounded-sm px-2.5 py-1 font-mono text-[10px] uppercase tracking-[0.14em] ${
              copilot?.configured
                ? "bg-success-soft text-success"
                : "bg-warning-soft text-warning"
            }`}
          >
            {copilot?.configured ? "Configured" : "Not set"}
          </span>
        </div>
        <p className="text-sm text-ink-secondary leading-relaxed">
          {copilot?.message ??
            "API keys are loaded strictly from backend environment variables (.env) and never exposed to the browser."}
        </p>
      </section>

      {/* Structured Memory & Privacy */}
      <section className="reveal reveal-4 rounded-lg border border-border bg-surface p-6 shadow-[var(--shadow-paper)] space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border/70 pb-3">
          <div>
            <div className="flex items-center gap-2">
              <Brain className="h-4 w-4 text-accent" />
              <h2 className="font-display text-2xl text-ink">
                Memory &amp; privacy controls
              </h2>
            </div>
            <p className="text-xs text-ink-secondary mt-0.5">
              Inspect, pause, or delete the structured context and feedback LifeOS remembers for you.
            </p>
          </div>
          {memories.length > 0 && (
            <button
              type="button"
              onClick={async () => {
                await api.clearAllMemories();
                setMemories([]);
                pushToast("success", "All stored memories cleared.");
              }}
              className="rounded-md border border-danger/35 px-3 py-1.5 text-xs font-medium text-danger hover:bg-danger-soft"
            >
              Clear all memories
            </button>
          )}
        </div>

        <form
          onSubmit={async (e) => {
            e.preventDefault();
            if (!memKey.trim() || !memContent.trim()) return;
            try {
              const created = await api.createMemory({
                category: memCategory,
                key: memKey,
                content: memContent,
              });
              setMemories((prev) => [created, ...prev]);
              setMemKey("");
              setMemContent("");
              pushToast("success", "Memory saved.");
            } catch (err) {
              pushToast(
                "error",
                err instanceof ApiError ? err.detail : "Could not save memory.",
              );
            }
          }}
          className="grid gap-2.5 sm:grid-cols-[150px_180px_1fr_auto] items-center rounded-md border border-border bg-canvas/60 p-3"
        >
          <select
            value={memCategory}
            onChange={(e) => setMemCategory(e.target.value as MemoryCategory)}
            aria-label="Memory category"
            className="rounded border border-border-strong bg-surface px-2.5 py-1.5 text-xs text-ink"
          >
            <option value="preference">Preference</option>
            <option value="decision">Decision</option>
            <option value="goal_context">Goal context</option>
            <option value="feedback">Feedback</option>
            <option value="ongoing_context">Ongoing context</option>
          </select>
          <input
            type="text"
            value={memKey}
            onChange={(e) => setMemKey(e.target.value)}
            placeholder="Short label"
            className="rounded border border-border-strong bg-surface px-2.5 py-1.5 text-xs text-ink outline-none focus:border-accent"
          />
          <input
            type="text"
            value={memContent}
            onChange={(e) => setMemContent(e.target.value)}
            placeholder="e.g., Prefer deep coding blocks in the morning"
            className="rounded border border-border-strong bg-surface px-2.5 py-1.5 text-xs text-ink outline-none focus:border-accent"
          />
          <button
            type="submit"
            className="rounded bg-accent px-3 py-1.5 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover"
          >
            Add
          </button>
        </form>

        {memories.length === 0 ? (
          <p className="text-xs text-ink-muted">
            No structured memories stored yet. Rejecting a proposal with feedback or adding a note here will appear in this list.
          </p>
        ) : (
          <ul className="divide-y divide-border/70">
            {memories.map((m) => (
              <li
                key={m.id}
                className="flex items-start justify-between gap-3 py-3 text-xs"
              >
                <div className="space-y-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded bg-surface-subtle px-1.5 py-0.5 font-mono text-[10px] uppercase text-ink-muted">
                      {m.category.replace("_", " ")}
                    </span>
                    <span className="font-semibold text-ink">{m.key}</span>
                    <span className="font-mono text-[10px] text-ink-muted">
                      ({m.source})
                    </span>
                  </div>
                  <p className={m.is_active ? "text-ink-secondary" : "text-ink-muted line-through"}>
                    {m.content}
                  </p>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={async () => {
                      const updated = await api.updateMemory(m.id, {
                        is_active: !m.is_active,
                      });
                      setMemories((prev) =>
                        prev.map((item) => (item.id === m.id ? updated : item)),
                      );
                    }}
                    className="rounded border border-border px-2 py-1 text-[11px] text-ink-secondary hover:text-ink"
                  >
                    {m.is_active ? "Pause" : "Resume"}
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      await api.deleteMemory(m.id);
                      setMemories((prev) => prev.filter((item) => item.id !== m.id));
                    }}
                    className="rounded p-1 text-ink-muted hover:bg-danger-soft hover:text-danger"
                    aria-label={`Delete memory ${m.key}`}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Account deletion / Privacy */}
      <section className="reveal reveal-5 rounded-lg border border-danger/25 bg-surface p-6 space-y-3">
        <div className="flex items-center gap-2 text-danger">
          <AlertTriangle className="h-4 w-4" />
          <h2 className="font-display text-2xl">Delete account</h2>
        </div>
        <p className="text-sm text-ink-secondary">
          Permanently remove your user profile, preferences, and all associated
          LifeOS data from the database. This action cannot be undone.
        </p>
        {!confirmDelete ? (
          <button
            type="button"
            onClick={() => setConfirmDelete(true)}
            className="rounded-md border border-danger/40 px-3.5 py-2 text-xs font-medium text-danger hover:bg-danger-soft transition-colors"
          >
            Delete my account
          </button>
        ) : (
          <div className="flex flex-wrap items-center gap-2.5 pt-1">
            <button
              type="button"
              disabled={deleting}
              onClick={handleDeleteAccount}
              className="rounded-md bg-danger px-3.5 py-2 text-xs font-medium text-[#fffdf9] hover:opacity-90 disabled:opacity-60"
            >
              {deleting ? "Deleting..." : "Yes, permanently delete"}
            </button>
            <button
              type="button"
              onClick={() => setConfirmDelete(false)}
              className="rounded-md border border-border-strong px-3.5 py-2 text-xs font-medium text-ink-secondary hover:text-ink"
            >
              Cancel
            </button>
          </div>
        )}
      </section>

      <ToastStack
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((item) => item.id !== id))}
      />
    </div>
  );
}
