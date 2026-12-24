import { useCallback, useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, Circle, Plus, Trash2 } from "lucide-react";
import { ToastStack, type ToastMessage } from "../../components/Toast";
import { api, ApiError } from "../../services/api";
import type { Goal, GoalPriority, LifeArea, Project, Task } from "../../types/api";

export function ProjectsPage() {
  const [lifeAreas, setLifeAreas] = useState<LifeArea[]>([]);
  const [goals, setGoals] = useState<Goal[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);

  // Create Goal form
  const [goalTitle, setGoalTitle] = useState("");
  const [goalAreaId, setGoalAreaId] = useState("");
  const [goalPriority, setGoalPriority] = useState<GoalPriority>("high");
  const [goalTarget, setGoalTarget] = useState("");

  // Create Project form
  const [projName, setProjName] = useState("");
  const [projGoalId, setProjGoalId] = useState("");
  const [projAreaId, setProjAreaId] = useState("");
  const [projDeadline, setProjDeadline] = useState("");

  // Milestone input per project
  const [milestoneInputs, setMilestoneInputs] = useState<Record<string, string>>({});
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
      const [areas, goalList, projList, taskList] = await Promise.all([
        api.listLifeAreas(),
        api.listGoals(),
        api.listProjects(),
        api.listTasks(),
      ]);
      setLifeAreas(areas);
      setGoals(goalList);
      setProjects(projList);
      setTasks(taskList);
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Failed to load goals & projects.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleCreateGoal = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await api.createGoal({
        title: goalTitle,
        life_area_id: goalAreaId || null,
        priority: goalPriority,
        target_date: goalTarget || null,
      });
      setGoalTitle("");
      setGoalTarget("");
      pushToast("success", "Goal created.");
      await loadAll();
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not create goal.");
    }
  };

  const handleCreateProject = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await api.createProject({
        name: projName,
        goal_id: projGoalId || null,
        life_area_id: projAreaId || null,
        deadline: projDeadline || null,
        status: "in_progress",
      });
      setProjName("");
      setProjDeadline("");
      pushToast("success", "Project created.");
      await loadAll();
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not create project.");
    }
  };

  const handleAddMilestone = async (projectId: string) => {
    const title = (milestoneInputs[projectId] ?? "").trim();
    if (!title) return;
    try {
      await api.createMilestone(projectId, { title });
      setMilestoneInputs((prev) => ({ ...prev, [projectId]: "" }));
      await loadAll();
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not add milestone.");
    }
  };

  const areaName = (id: string | null) =>
    lifeAreas.find((a) => a.id === id)?.name ?? "General";
  const goalName = (id: string | null) =>
    goals.find((g) => g.id === id)?.title ?? null;

  return (
    <div className="space-y-10">
      <header className="reveal reveal-1 border-b border-border pb-6 space-y-1.5">
        <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-signal">
          Life Area → Goal → Project → Milestone → Task
        </p>
        <h1 className="font-display text-4xl sm:text-5xl text-ink">
          Goals &amp; <span className="italic">Projects</span>
        </h1>
        <p className="text-[15px] text-ink-secondary">
          Break long-term goals into concrete projects and milestones so daily work stays anchored.
        </p>
      </header>

      {/* Create Goal + Create Project Forms */}
      <section className="reveal reveal-2 grid gap-6 lg:grid-cols-2">
        <form
          onSubmit={handleCreateGoal}
          className="rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-3"
        >
          <h2 className="font-display text-2xl text-ink">New goal</h2>
          <input
            type="text"
            required
            value={goalTitle}
            onChange={(e) => setGoalTitle(e.target.value)}
            placeholder="e.g., Get a software engineering internship"
            className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink outline-none focus:border-accent"
          />
          <div className="grid gap-2.5 sm:grid-cols-3">
            <select
              value={goalAreaId}
              onChange={(e) => setGoalAreaId(e.target.value)}
              className="rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 text-xs text-ink"
            >
              <option value="">Life Area (optional)</option>
              {lifeAreas.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name}
                </option>
              ))}
            </select>
            <select
              value={goalPriority}
              onChange={(e) => setGoalPriority(e.target.value as GoalPriority)}
              className="rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 text-xs text-ink"
            >
              <option value="low">Low priority</option>
              <option value="medium">Medium priority</option>
              <option value="high">High priority</option>
              <option value="critical">Critical</option>
            </select>
            <input
              type="date"
              value={goalTarget}
              onChange={(e) => setGoalTarget(e.target.value)}
              className="rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-xs text-ink"
            />
          </div>
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-md bg-accent px-3.5 py-2 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover"
          >
            <Plus className="h-3.5 w-3.5" />
            <span>Create goal</span>
          </button>
        </form>

        <form
          onSubmit={handleCreateProject}
          className="rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-3"
        >
          <h2 className="font-display text-2xl text-ink">New project</h2>
          <input
            type="text"
            required
            value={projName}
            onChange={(e) => setProjName(e.target.value)}
            placeholder="e.g., Build portfolio & DSA prep"
            className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink outline-none focus:border-accent"
          />
          <div className="grid gap-2.5 sm:grid-cols-3">
            <select
              value={projGoalId}
              onChange={(e) => setProjGoalId(e.target.value)}
              className="rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 text-xs text-ink"
            >
              <option value="">Link goal (optional)</option>
              {goals.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.title}
                </option>
              ))}
            </select>
            <select
              value={projAreaId}
              onChange={(e) => setProjAreaId(e.target.value)}
              className="rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 text-xs text-ink"
            >
              <option value="">Life Area (inherit)</option>
              {lifeAreas.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name}
                </option>
              ))}
            </select>
            <input
              type="date"
              value={projDeadline}
              onChange={(e) => setProjDeadline(e.target.value)}
              className="rounded-md border border-border-strong bg-surface-elevated px-2.5 py-2 font-mono text-xs text-ink"
            />
          </div>
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-md bg-accent px-3.5 py-2 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover"
          >
            <Plus className="h-3.5 w-3.5" />
            <span>Create project</span>
          </button>
        </form>
      </section>

      {/* Goals list */}
      <section className="reveal reveal-3 space-y-3">
        <h2 className="font-display text-3xl text-ink">Goals</h2>
        {loading ? (
          <div className="h-20 rounded-lg bg-surface-subtle animate-pulse" />
        ) : goals.length === 0 ? (
          <p className="rounded-lg border border-dashed border-border-strong p-6 text-sm text-ink-muted">
            No goals defined yet.
          </p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {goals.map((goal) => (
              <div
                key={goal.id}
                className="rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-3"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-ink-muted">
                      {areaName(goal.life_area_id)} · {goal.priority}
                    </span>
                    <h3 className="text-base font-semibold text-ink">{goal.title}</h3>
                  </div>
                  <button
                    type="button"
                    onClick={async () => {
                      await api.deleteGoal(goal.id);
                      await loadAll();
                    }}
                    className="text-ink-muted hover:text-danger"
                    aria-label={`Delete goal ${goal.title}`}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>

                <div className="space-y-1">
                  <div className="flex justify-between font-mono text-[11px] text-ink-secondary">
                    <span>
                      {goal.project_count} projects · {goal.completed_task_count}/
                      {goal.task_count} tasks
                    </span>
                    <span>{goal.progress_percent}%</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-surface-subtle overflow-hidden">
                    <div
                      className="h-full bg-accent transition-all"
                      style={{ width: `${goal.progress_percent}%` }}
                    />
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Projects & Milestones */}
      <section className="reveal reveal-4 space-y-3">
        <h2 className="font-display text-3xl text-ink">Projects &amp; milestones</h2>
        {loading ? (
          <div className="h-24 rounded-lg bg-surface-subtle animate-pulse" />
        ) : projects.length === 0 ? (
          <p className="rounded-lg border border-dashed border-border-strong p-6 text-sm text-ink-muted">
            No projects created yet.
          </p>
        ) : (
          <div className="space-y-4">
            {projects.map((project) => {
              const linkedGoal = goalName(project.goal_id);
              const projectTasks = tasks.filter(
                (t) => t.project_id === project.id && t.status !== "cancelled",
              );
              return (
                <div
                  key={project.id}
                  className="rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-4"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2 font-mono text-[10px] uppercase tracking-[0.14em] text-ink-muted">
                        <span>{areaName(project.life_area_id)}</span>
                        {linkedGoal && (
                          <>
                            <span>·</span>
                            <span className="text-accent">Goal: {linkedGoal}</span>
                          </>
                        )}
                        {project.deadline && (
                          <>
                            <span>·</span>
                            <span>Due {project.deadline}</span>
                          </>
                        )}
                      </div>
                      <h3 className="font-display text-2xl text-ink">{project.name}</h3>
                    </div>

                    <div className="flex items-center gap-3">
                      <span className="font-mono text-xs text-ink-secondary">
                        {project.progress_percent}%
                      </span>
                      <button
                        type="button"
                        onClick={async () => {
                          await api.deleteProject(project.id);
                          await loadAll();
                        }}
                        className="text-ink-muted hover:text-danger"
                        aria-label={`Delete project ${project.name}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>

                  <div className="h-1.5 rounded-full bg-surface-subtle overflow-hidden">
                    <div
                      className="h-full bg-signal transition-all"
                      style={{ width: `${project.progress_percent}%` }}
                    />
                  </div>

                  {/* Milestones */}
                  <div className="space-y-2 border-t border-border/70 pt-3">
                    <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink-muted">
                      Milestones ({project.milestones.length}) · {projectTasks.length} tasks
                    </p>
                    {project.milestones.map((m) => (
                      <div
                        key={m.id}
                        className="flex items-center justify-between gap-2 text-sm"
                      >
                        <button
                          type="button"
                          onClick={async () => {
                            await api.updateMilestone(project.id, m.id, {
                              is_completed: !m.is_completed,
                            });
                            await loadAll();
                          }}
                          className="flex items-center gap-2 text-left"
                        >
                          {m.is_completed ? (
                            <CheckCircle2 className="h-4 w-4 text-success shrink-0" />
                          ) : (
                            <Circle className="h-4 w-4 text-ink-muted shrink-0" />
                          )}
                          <span
                            className={
                              m.is_completed ? "line-through text-ink-muted" : "text-ink"
                            }
                          >
                            {m.title}
                          </span>
                        </button>
                        <button
                          type="button"
                          onClick={async () => {
                            await api.deleteMilestone(project.id, m.id);
                            await loadAll();
                          }}
                          className="text-ink-muted hover:text-danger"
                          aria-label={`Delete milestone ${m.title}`}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    ))}

                    <div className="flex gap-2 pt-1">
                      <input
                        type="text"
                        value={milestoneInputs[project.id] ?? ""}
                        onChange={(e) =>
                          setMilestoneInputs((prev) => ({
                            ...prev,
                            [project.id]: e.target.value,
                          }))
                        }
                        onKeyDown={(e) => {
                          if (e.key === "Enter") {
                            e.preventDefault();
                            void handleAddMilestone(project.id);
                          }
                        }}
                        placeholder="Add milestone..."
                        className="flex-1 rounded-md border border-border-strong bg-canvas/70 px-3 py-1.5 text-xs text-ink outline-none focus:border-accent"
                      />
                      <button
                        type="button"
                        onClick={() => void handleAddMilestone(project.id)}
                        className="rounded-md border border-border-strong bg-surface px-3 py-1.5 text-xs font-medium text-ink hover:border-accent"
                      >
                        Add
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      <ToastStack
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  );
}
