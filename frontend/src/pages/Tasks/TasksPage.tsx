import { useCallback, useEffect, useState } from "react";
import {
  CalendarPlus,
  CheckCircle2,
  Circle,
  Link2,
  Plus,
  Trash2,
} from "lucide-react";
import { QuickEventModal, QuickTaskModal } from "../../components/QuickModals";
import { ToastStack, type ToastMessage } from "../../components/Toast";
import { api, ApiError } from "../../services/api";
import type {
  LifeArea,
  Project,
  Task,
  TaskPriority,
  TaskStatus,
} from "../../types/api";

const STATUS_OPTIONS: TaskStatus[] = [
  "inbox",
  "not_started",
  "in_progress",
  "completed",
  "deferred",
  "cancelled",
];

const PRIORITY_BADGE: Record<TaskPriority, string> = {
  urgent: "bg-danger-soft text-danger",
  high: "bg-signal-soft text-signal",
  medium: "bg-surface-subtle text-ink-secondary",
  low: "bg-surface-subtle text-ink-muted",
};

export function TasksPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [lifeAreas, setLifeAreas] = useState<LifeArea[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);

  const [statusFilter, setStatusFilter] = useState<string>("open");
  const [areaFilter, setAreaFilter] = useState<string>("");
  const [taskModalOpen, setTaskModalOpen] = useState(false);
  const [scheduleTaskId, setScheduleTaskId] = useState<string | null>(null);
  const [depDraft, setDepDraft] = useState<Record<string, string>>({});
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const pushToast = (kind: "success" | "error", text: string) => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((prev) => [...prev, { id, kind, text }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 3500);
  };

  const loadAll = useCallback(async () => {
    try {
      const [taskList, areaList, projList] = await Promise.all([
        api.listTasks(),
        api.listLifeAreas(),
        api.listProjects(),
      ]);
      setTasks(taskList);
      setLifeAreas(areaList);
      setProjects(projList);
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Failed to load tasks.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const filteredTasks = tasks.filter((task) => {
    if (statusFilter === "open") {
      if (task.status === "completed" || task.status === "cancelled") return false;
    } else if (statusFilter !== "all" && task.status !== statusFilter) {
      return false;
    }
    if (areaFilter && task.life_area_id !== areaFilter) return false;
    return true;
  });

  const taskTitleById = (id: string) =>
    tasks.find((t) => t.id === id)?.title ?? "Unknown task";

  const projectNameById = (id: string | null) =>
    projects.find((p) => p.id === id)?.name ?? null;

  const areaNameById = (id: string | null) =>
    lifeAreas.find((a) => a.id === id)?.name ?? null;

  const handleToggleComplete = async (task: Task) => {
    try {
      if (task.status === "completed") {
        await api.updateTask(task.id, { status: "not_started" });
      } else {
        await api.completeTask(task.id);
      }
      await loadAll();
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not update task.");
    }
  };

  const handleAddDependency = async (taskId: string) => {
    const depId = depDraft[taskId];
    if (!depId) return;
    try {
      await api.addTaskDependency(taskId, depId);
      setDepDraft((prev) => ({ ...prev, [taskId]: "" }));
      pushToast("success", "Dependency added.");
      await loadAll();
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not add dependency.");
    }
  };

  return (
    <div className="space-y-8">
      <header className="reveal reveal-1 border-b border-border pb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-1.5">
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-signal">
            Execution &amp; dependencies
          </p>
          <h1 className="font-display text-4xl sm:text-5xl text-ink">Tasks</h1>
          <p className="text-[15px] text-ink-secondary">
            Track priorities, statuses, duration estimates, dependencies, and schedule blocks.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setTaskModalOpen(true)}
          className="inline-flex items-center gap-1.5 self-start sm:self-auto rounded-md bg-accent px-4 py-2 text-sm font-medium text-[#fffdf9] hover:bg-accent-hover transition-colors"
        >
          <Plus className="h-4 w-4" />
          <span>New task</span>
        </button>
      </header>

      {/* Filters */}
      <section className="reveal reveal-2 flex flex-wrap items-center gap-3">
        <div className="flex flex-wrap gap-1.5">
          {[
            { key: "open", label: "Open" },
            { key: "all", label: "All" },
            ...STATUS_OPTIONS.map((s) => ({
              key: s,
              label: s.replace("_", " "),
            })),
          ].map((tab) => (
            <button
              key={tab.key}
              type="button"
              onClick={() => setStatusFilter(tab.key)}
              className={`rounded-md px-3 py-1.5 text-xs font-medium capitalize transition-colors ${
                statusFilter === tab.key
                  ? "bg-accent text-[#fffdf9]"
                  : "border border-border bg-surface text-ink-secondary hover:text-ink"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <select
          value={areaFilter}
          onChange={(e) => setAreaFilter(e.target.value)}
          aria-label="Filter by life area"
          className="ml-auto rounded-md border border-border-strong bg-surface px-3 py-1.5 text-xs text-ink"
        >
          <option value="">All life areas</option>
          {lifeAreas.map((a) => (
            <option key={a.id} value={a.id}>
              {a.name}
            </option>
          ))}
        </select>
      </section>

      {/* Task List */}
      <section className="reveal reveal-3 rounded-lg border border-border bg-surface shadow-[var(--shadow-paper)] overflow-hidden">
        {loading ? (
          <div className="p-6 space-y-3">
            <div className="h-12 rounded bg-surface-subtle animate-pulse" />
            <div className="h-12 rounded bg-surface-subtle animate-pulse" />
          </div>
        ) : filteredTasks.length === 0 ? (
          <div className="p-8 text-center space-y-3">
            <p className="text-sm text-ink-secondary">
              No tasks match this filter yet.
            </p>
            <button
              type="button"
              onClick={() => setTaskModalOpen(true)}
              className="rounded-md bg-accent px-4 py-2 text-xs font-medium text-[#fffdf9]"
            >
              Create a task
            </button>
          </div>
        ) : (
          <ul className="divide-y divide-border/80">
            {filteredTasks.map((task) => {
              const projName = projectNameById(task.project_id);
              const areaName = areaNameById(task.life_area_id);
              const candidateDeps = tasks.filter(
                (other) =>
                  other.id !== task.id && !task.dependency_ids.includes(other.id),
              );

              return (
                <li key={task.id} className="p-4 sm:p-5 space-y-3 hover:bg-canvas/40">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="flex items-start gap-3 min-w-0 flex-1">
                      <button
                        type="button"
                        onClick={() => void handleToggleComplete(task)}
                        className="mt-0.5 text-ink-muted hover:text-accent shrink-0"
                        aria-label={`Toggle complete ${task.title}`}
                      >
                        {task.status === "completed" ? (
                          <CheckCircle2 className="h-5 w-5 text-success" />
                        ) : (
                          <Circle className="h-5 w-5" />
                        )}
                      </button>

                      <div className="min-w-0 space-y-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <h3
                            className={`text-sm font-semibold ${
                              task.status === "completed"
                                ? "line-through text-ink-muted"
                                : "text-ink"
                            }`}
                          >
                            {task.title}
                          </h3>
                          {task.blocked_by_count > 0 && (
                            <span className="rounded-sm bg-warning-soft px-2 py-0.5 font-mono text-[10px] text-warning">
                              Blocked by {task.blocked_by_count}
                            </span>
                          )}
                          {task.postpone_count > 0 && (
                            <span className="font-mono text-[10px] text-ink-muted">
                              Deferred {task.postpone_count}×
                            </span>
                          )}
                        </div>

                        {task.description && (
                          <p className="text-xs text-ink-secondary">{task.description}</p>
                        )}

                        <div className="flex flex-wrap items-center gap-2.5 font-mono text-[11px] text-ink-muted">
                          {areaName && <span>{areaName}</span>}
                          {projName && <span>· {projName}</span>}
                          {task.due_date && <span>· Due {task.due_date}</span>}
                          {task.estimated_duration_minutes && (
                            <span>· ~{task.estimated_duration_minutes}m</span>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      <select
                        value={task.priority}
                        aria-label={`Priority for ${task.title}`}
                        onChange={async (e) => {
                          await api.updateTask(task.id, {
                            priority: e.target.value as TaskPriority,
                          });
                          await loadAll();
                        }}
                        className={`rounded-sm px-2 py-1 font-mono text-[10px] uppercase tracking-wider border border-transparent ${
                          PRIORITY_BADGE[task.priority]
                        }`}
                      >
                        <option value="low">low</option>
                        <option value="medium">medium</option>
                        <option value="high">high</option>
                        <option value="urgent">urgent</option>
                      </select>

                      <select
                        value={task.status}
                        aria-label={`Status for ${task.title}`}
                        onChange={async (e) => {
                          await api.updateTask(task.id, {
                            status: e.target.value as TaskStatus,
                          });
                          await loadAll();
                        }}
                        className="rounded border border-border-strong bg-surface px-2 py-1 text-xs capitalize text-ink"
                      >
                        {STATUS_OPTIONS.map((s) => (
                          <option key={s} value={s}>
                            {s.replace("_", " ")}
                          </option>
                        ))}
                      </select>

                      <button
                        type="button"
                        onClick={() => setScheduleTaskId(task.id)}
                        className="inline-flex items-center gap-1 rounded border border-border-strong bg-surface px-2.5 py-1 text-xs font-medium text-ink hover:border-accent hover:text-accent"
                        title="Schedule onto calendar"
                      >
                        <CalendarPlus className="h-3.5 w-3.5" />
                        <span>Schedule</span>
                      </button>

                      <button
                        type="button"
                        onClick={async () => {
                          await api.deleteTask(task.id);
                          pushToast("success", "Task deleted.");
                          await loadAll();
                        }}
                        className="rounded p-1.5 text-ink-muted hover:bg-danger-soft hover:text-danger"
                        aria-label={`Delete ${task.title}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>

                  {/* Dependencies strip */}
                  <div className="pl-8 flex flex-wrap items-center gap-2 text-xs">
                    {task.dependency_ids.map((depId) => (
                      <span
                        key={depId}
                        className="inline-flex items-center gap-1 rounded bg-surface-subtle px-2 py-0.5 text-[11px] text-ink-secondary"
                      >
                        <Link2 className="h-3 w-3 text-ink-muted" />
                        <span>After: {taskTitleById(depId)}</span>
                        <button
                          type="button"
                          onClick={async () => {
                            await api.removeTaskDependency(task.id, depId);
                            await loadAll();
                          }}
                          className="ml-1 text-ink-muted hover:text-danger"
                          aria-label="Remove dependency"
                        >
                          ×
                        </button>
                      </span>
                    ))}

                    {candidateDeps.length > 0 && (
                      <div className="inline-flex items-center gap-1.5">
                        <select
                          value={depDraft[task.id] ?? ""}
                          onChange={(e) =>
                            setDepDraft((prev) => ({
                              ...prev,
                              [task.id]: e.target.value,
                            }))
                          }
                          aria-label={`Add dependency for ${task.title}`}
                          className="rounded border border-border bg-canvas px-2 py-0.5 text-[11px] text-ink-secondary"
                        >
                          <option value="">+ Depends on...</option>
                          {candidateDeps.map((cand) => (
                            <option key={cand.id} value={cand.id}>
                              {cand.title}
                            </option>
                          ))}
                        </select>
                        {depDraft[task.id] && (
                          <button
                            type="button"
                            onClick={() => void handleAddDependency(task.id)}
                            className="rounded bg-accent-soft px-2 py-0.5 text-[11px] font-medium text-accent"
                          >
                            Link
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </section>

      <QuickTaskModal
        open={taskModalOpen}
        lifeAreas={lifeAreas}
        projects={projects}
        onClose={() => setTaskModalOpen(false)}
        onCreated={() => {
          pushToast("success", "Task created.");
          void loadAll();
        }}
      />

      <QuickEventModal
        open={scheduleTaskId !== null}
        tasks={tasks}
        lifeAreas={lifeAreas}
        initialTaskId={scheduleTaskId}
        onClose={() => setScheduleTaskId(null)}
        onCreated={() => {
          pushToast("success", "Task scheduled on calendar.");
          void loadAll();
        }}
      />

      <ToastStack
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  );
}
