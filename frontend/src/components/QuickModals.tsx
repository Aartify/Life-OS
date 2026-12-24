import { useState, type FormEvent } from "react";
import { X, AlertTriangle } from "lucide-react";
import { api, ApiError } from "../services/api";
import type {
  CommitmentType,
  ConflictItem,
  LifeArea,
  Project,
  RecurrenceRule,
  Task,
  TaskPriority,
} from "../types/api";

export function QuickTaskModal({
  open,
  lifeAreas,
  projects,
  onClose,
  onCreated,
}: {
  open: boolean;
  lifeAreas: LifeArea[];
  projects: Project[];
  onClose: () => void;
  onCreated: () => void;
}) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState<TaskPriority>("medium");
  const [dueDate, setDueDate] = useState("");
  const [estimatedMinutes, setEstimatedMinutes] = useState("45");
  const [lifeAreaId, setLifeAreaId] = useState("");
  const [projectId, setProjectId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (!open) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await api.createTask({
        title,
        description: description || undefined,
        priority,
        due_date: dueDate || null,
        estimated_duration_minutes: estimatedMinutes ? Number(estimatedMinutes) : null,
        life_area_id: lifeAreaId || null,
        project_id: projectId || null,
      });
      setTitle("");
      setDescription("");
      setDueDate("");
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Could not create task.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/35 backdrop-blur-[2px] p-4">
      <div className="w-full max-w-lg rounded-lg border border-border bg-surface p-6 shadow-[var(--shadow-panel)] space-y-4">
        <div className="flex items-center justify-between border-b border-border/80 pb-3">
          <h2 className="font-display text-2xl text-ink">New task</h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-ink-muted hover:text-ink"
            aria-label="Close modal"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <p className="rounded bg-danger-soft px-3 py-2 text-xs text-danger">{error}</p>
          )}
          <div className="space-y-1">
            <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
              Title
            </label>
            <input
              type="text"
              required
              autoFocus
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Practice DSA binary trees"
              className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink outline-none focus:border-accent"
            />
          </div>

          <div className="space-y-1">
            <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
              Notes
            </label>
            <textarea
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Optional context or deliverables"
              className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink outline-none focus:border-accent"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                Priority
              </label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value as TaskPriority)}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 text-sm text-ink"
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
            </div>
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                Due date
              </label>
              <input
                type="date"
                value={dueDate}
                onChange={(e) => setDueDate(e.target.value)}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-xs text-ink"
              />
            </div>
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                Est. minutes
              </label>
              <input
                type="number"
                min={5}
                max={1440}
                step={5}
                value={estimatedMinutes}
                onChange={(e) => setEstimatedMinutes(e.target.value)}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-sm text-ink"
              />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                Life Area
              </label>
              <select
                value={lifeAreaId}
                onChange={(e) => setLifeAreaId(e.target.value)}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 text-sm text-ink"
              >
                <option value="">None</option>
                {lifeAreas.map((area) => (
                  <option key={area.id} value={area.id}>
                    {area.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                Project
              </label>
              <select
                value={projectId}
                onChange={(e) => setProjectId(e.target.value)}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 text-sm text-ink"
              >
                <option value="">None</option>
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-border-strong px-4 py-2 text-sm text-ink-secondary hover:text-ink"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-[#fffdf9] hover:bg-accent-hover disabled:opacity-60"
            >
              {submitting ? "Creating..." : "Create task"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function defaultDateTimeRange(): { date: string; start: string; end: string } {
  const now = new Date();
  const yyyy = now.getFullYear();
  const mm = String(now.getMonth() + 1).padStart(2, "0");
  const dd = String(now.getDate()).padStart(2, "0");
  const nextHour = (now.getHours() + 1) % 24;
  const endHour = (nextHour + 1) % 24;
  return {
    date: `${yyyy}-${mm}-${dd}`,
    start: `${String(nextHour).padStart(2, "0")}:00`,
    end: `${String(endHour).padStart(2, "0")}:00`,
  };
}

export function QuickEventModal({
  open,
  tasks,
  lifeAreas,
  initialTaskId,
  initialDate,
  onClose,
  onCreated,
}: {
  open: boolean;
  tasks: Task[];
  lifeAreas: LifeArea[];
  initialTaskId?: string | null;
  initialDate?: string | null;
  onClose: () => void;
  onCreated: () => void;
}) {
  const defaults = defaultDateTimeRange();
  const [title, setTitle] = useState("");
  const [dateStr, setDateStr] = useState(initialDate ?? defaults.date);
  const [startTime, setStartTime] = useState(defaults.start);
  const [endTime, setEndTime] = useState(defaults.end);
  const [commitmentType, setCommitmentType] = useState<CommitmentType>("flexible");
  const [recurrence, setRecurrence] = useState<RecurrenceRule>("none");
  const [taskId, setTaskId] = useState(initialTaskId ?? "");
  const [lifeAreaId, setLifeAreaId] = useState("");
  const [conflicts, setConflicts] = useState<ConflictItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (!open) return null;

  const selectedTask = tasks.find((t) => t.id === taskId);

  const checkLiveConflicts = async (d: string, st: string, en: string, tid: string) => {
    if (!d || !st || !en) return;
    const startIso = new Date(`${d}T${st}:00`).toISOString();
    const endIso = new Date(`${d}T${en}:00`).toISOString();
    if (endIso <= startIso) return;
    try {
      const res = await api.checkConflicts({
        start_time: startIso,
        end_time: endIso,
        task_id: tid || undefined,
      });
      setConflicts(res.conflicts);
    } catch {
      // Ignore silent conflict preview errors
    }
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    const startIso = new Date(`${dateStr}T${startTime}:00`).toISOString();
    const endIso = new Date(`${dateStr}T${endTime}:00`).toISOString();
    if (endIso <= startIso) {
      setError("End time must be after start time.");
      return;
    }

    setSubmitting(true);
    try {
      await api.createCalendarEvent({
        title: title.trim() || selectedTask?.title || "Scheduled Block",
        start_time: startIso,
        end_time: endIso,
        commitment_type: commitmentType,
        event_type: taskId ? "task_block" : "event",
        recurrence_rule: recurrence,
        task_id: taskId || null,
        life_area_id: lifeAreaId || null,
      });
      setTitle("");
      setConflicts([]);
      onCreated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Could not schedule event.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/35 backdrop-blur-[2px] p-4">
      <div className="w-full max-w-lg rounded-lg border border-border bg-surface p-6 shadow-[var(--shadow-panel)] space-y-4">
        <div className="flex items-center justify-between border-b border-border/80 pb-3">
          <h2 className="font-display text-2xl text-ink">Schedule event or block</h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-ink-muted hover:text-ink"
            aria-label="Close modal"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <p className="rounded bg-danger-soft px-3 py-2 text-xs text-danger">{error}</p>
          )}

          <div className="space-y-1">
            <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
              Title
            </label>
            <input
              type="text"
              required={!taskId}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder={selectedTask ? selectedTask.title : "Lectures, Workout, Deep Work..."}
              className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink outline-none focus:border-accent"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                Date
              </label>
              <input
                type="date"
                required
                value={dateStr}
                onChange={(e) => {
                  setDateStr(e.target.value);
                  void checkLiveConflicts(e.target.value, startTime, endTime, taskId);
                }}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-xs text-ink"
              />
            </div>
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                Start
              </label>
              <input
                type="time"
                required
                value={startTime}
                onChange={(e) => {
                  setStartTime(e.target.value);
                  void checkLiveConflicts(dateStr, e.target.value, endTime, taskId);
                }}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-xs text-ink"
              />
            </div>
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                End
              </label>
              <input
                type="time"
                required
                value={endTime}
                onChange={(e) => {
                  setEndTime(e.target.value);
                  void checkLiveConflicts(dateStr, startTime, e.target.value, taskId);
                }}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-xs text-ink"
              />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                Commitment type
              </label>
              <select
                value={commitmentType}
                onChange={(e) => setCommitmentType(e.target.value as CommitmentType)}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 text-sm text-ink"
              >
                <option value="flexible">Flexible (can be rescheduled)</option>
                <option value="fixed">Fixed (protected commitment)</option>
              </select>
            </div>
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                Recurrence
              </label>
              <select
                value={recurrence}
                onChange={(e) => setRecurrence(e.target.value as RecurrenceRule)}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 text-sm text-ink"
              >
                <option value="none">Does not repeat</option>
                <option value="daily">Daily</option>
                <option value="weekdays">Weekdays (Mon–Fri)</option>
                <option value="weekly">Weekly</option>
                <option value="monthly">Monthly</option>
              </select>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                Link task (optional)
              </label>
              <select
                value={taskId}
                onChange={(e) => {
                  const next = e.target.value;
                  setTaskId(next);
                  const found = tasks.find((t) => t.id === next);
                  if (found && !title) setTitle(found.title);
                  void checkLiveConflicts(dateStr, startTime, endTime, next);
                }}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 text-sm text-ink"
              >
                <option value="">None</option>
                {tasks
                  .filter((t) => t.status !== "completed" && t.status !== "cancelled")
                  .map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.title}
                    </option>
                  ))}
              </select>
            </div>
            <div className="space-y-1">
              <label className="block text-xs font-medium uppercase tracking-[0.1em] text-ink-secondary">
                Life Area (optional)
              </label>
              <select
                value={lifeAreaId}
                onChange={(e) => setLifeAreaId(e.target.value)}
                className="w-full rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 text-sm text-ink"
              >
                <option value="">None</option>
                {lifeAreas.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {conflicts.length > 0 && (
            <div className="rounded-md border border-warning/30 bg-warning-soft px-3 py-2.5 space-y-1">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-warning">
                <AlertTriangle className="h-3.5 w-3.5" />
                <span>Scheduling conflict detected</span>
              </div>
              <ul className="space-y-0.5 text-xs text-ink-secondary">
                {conflicts.map((c, idx) => (
                  <li key={idx}>• {c.message}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-border-strong px-4 py-2 text-sm text-ink-secondary hover:text-ink"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-[#fffdf9] hover:bg-accent-hover disabled:opacity-60"
            >
              {submitting ? "Scheduling..." : "Save to calendar"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
