import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  Calendar,
  CheckCircle2,
  Circle,
  Plus,
  StickyNote,
  Trash2,
} from "lucide-react";
import { ToastStack, type ToastMessage } from "../../components/Toast";
import { api, ApiError } from "../../services/api";
import type {
  Goal,
  Habit,
  LifeArea,
  LifeAreaNote,
  Project,
  Task,
} from "../../types/api";

export function LifeAreasPage() {
  const [areas, setAreas] = useState<LifeArea[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [notes, setNotes] = useState<LifeAreaNote[]>([]);
  const [goals, setGoals] = useState<Goal[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [habits, setHabits] = useState<Habit[]>([]);

  const [loading, setLoading] = useState(true);
  const [newAreaName, setNewAreaName] = useState("");
  const [newAreaDesc, setNewAreaDesc] = useState("");
  const [newAreaColor, setNewAreaColor] = useState("#1B4D42");

  const [noteTitle, setNoteTitle] = useState("");
  const [noteContent, setNoteContent] = useState("");
  const [noteDate, setNoteDate] = useState("");
  const [isImportantDate, setIsImportantDate] = useState(false);

  const [habitName, setHabitName] = useState("");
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
      const [areaList, goalList, projList, taskList, habitList] = await Promise.all([
        api.listLifeAreas(),
        api.listGoals(),
        api.listProjects(),
        api.listTasks(),
        api.listHabits(),
      ]);
      setAreas(areaList);
      setGoals(goalList);
      setProjects(projList);
      setTasks(taskList);
      setHabits(habitList);
      setSelectedId((prev) =>
        prev && areaList.some((a) => a.id === prev) ? prev : areaList[0]?.id ?? null,
      );
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Failed to load life areas.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (!selectedId) {
      setNotes([]);
      return;
    }
    api
      .listAreaNotes(selectedId)
      .then(setNotes)
      .catch(() => setNotes([]));
  }, [selectedId]);

  const selectedArea = areas.find((a) => a.id === selectedId) ?? null;
  const areaGoals = goals.filter((g) => g.life_area_id === selectedId);
  const areaProjects = projects.filter((p) => p.life_area_id === selectedId);
  const areaTasks = tasks.filter(
    (t) => t.life_area_id === selectedId && t.status !== "cancelled",
  );
  const areaHabits = habits.filter((h) => h.life_area_id === selectedId);

  const handleCreateArea = async (e: FormEvent) => {
    e.preventDefault();
    if (!newAreaName.trim()) return;
    try {
      const created = await api.createLifeArea({
        name: newAreaName,
        description: newAreaDesc || undefined,
        color: newAreaColor,
      });
      setNewAreaName("");
      setNewAreaDesc("");
      setSelectedId(created.id);
      pushToast("success", `Added '${created.name}' life area.`);
      await loadAll();
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not create life area.");
    }
  };

  const handleDeleteArea = async (area: LifeArea) => {
    try {
      await api.deleteLifeArea(area.id);
      pushToast("success", `Removed '${area.name}'.`);
      await loadAll();
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not delete life area.");
    }
  };

  const handleCreateNote = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedId || !noteTitle.trim()) return;
    try {
      await api.createAreaNote(selectedId, {
        title: noteTitle,
        content: noteContent,
        note_date: noteDate || null,
        is_important_date: isImportantDate,
      });
      setNoteTitle("");
      setNoteContent("");
      setNoteDate("");
      setIsImportantDate(false);
      setNotes(await api.listAreaNotes(selectedId));
      pushToast("success", "Note saved.");
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not save note.");
    }
  };

  const handleCreateHabit = async (e: FormEvent) => {
    e.preventDefault();
    if (!habitName.trim()) return;
    try {
      await api.createHabit({
        name: habitName,
        life_area_id: selectedId,
      });
      setHabitName("");
      pushToast("success", "Habit added.");
      await loadAll();
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not add habit.");
    }
  };

  const handleToggleHabit = async (habit: Habit) => {
    try {
      await api.logHabit(habit.id, { completed: !habit.completed_today });
      await loadAll();
    } catch (err) {
      pushToast("error", err instanceof ApiError ? err.detail : "Could not log habit.");
    }
  };

  return (
    <div className="space-y-8">
      <header className="reveal reveal-1 border-b border-border pb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-1.5">
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-signal">
            Coordination layer
          </p>
          <h1 className="font-display text-4xl sm:text-5xl text-ink">
            Life <span className="italic">Areas</span>
          </h1>
          <p className="text-[15px] text-ink-secondary">
            Connect goals, projects, tasks, habits, notes, and important dates across every sphere of your life.
          </p>
        </div>
      </header>

      <div className="reveal reveal-2 grid gap-6 lg:grid-cols-12">
        {/* Left Rail: Life Areas + Create custom */}
        <div className="lg:col-span-4 space-y-5">
          <div className="rounded-lg border border-border bg-surface shadow-[var(--shadow-paper)] overflow-hidden">
            <div className="border-b border-border px-4 py-3">
              <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink-muted">
                Your areas ({areas.length})
              </p>
            </div>
            {loading ? (
              <div className="p-4 space-y-2">
                <div className="h-10 rounded bg-surface-subtle animate-pulse" />
                <div className="h-10 rounded bg-surface-subtle animate-pulse" />
              </div>
            ) : (
              <ul className="divide-y divide-border/70">
                {areas.map((area) => {
                  const active = area.id === selectedId;
                  return (
                    <li key={area.id}>
                      <button
                        type="button"
                        onClick={() => setSelectedId(area.id)}
                        className={`w-full flex items-center justify-between px-4 py-3 text-left transition-colors ${
                          active
                            ? "bg-accent-soft/80 text-accent"
                            : "hover:bg-canvas/70 text-ink"
                        }`}
                      >
                        <div className="flex items-center gap-2.5 min-w-0">
                          <span
                            className="h-2.5 w-2.5 rounded-full shrink-0"
                            style={{ backgroundColor: area.color }}
                          />
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium">{area.name}</p>
                            <p className="text-[11px] text-ink-muted">
                              {area.goal_count} goals · {area.open_task_count} open tasks
                            </p>
                          </div>
                        </div>
                        <span className="font-mono text-[11px] text-ink-muted">
                          {area.progress_percent}%
                        </span>
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>

          <form
            onSubmit={handleCreateArea}
            className="rounded-lg border border-border bg-surface p-4 shadow-[var(--shadow-paper)] space-y-3"
          >
            <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ink-muted">
              Add custom life area
            </p>
            <div className="flex gap-2">
              <input
                type="text"
                required
                value={newAreaName}
                onChange={(e) => setNewAreaName(e.target.value)}
                placeholder="e.g., Creative Writing"
                className="flex-1 rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink outline-none focus:border-accent"
              />
              <input
                type="color"
                value={newAreaColor}
                onChange={(e) => setNewAreaColor(e.target.value)}
                aria-label="Category color"
                className="h-9 w-10 rounded border border-border-strong bg-surface p-0.5"
              />
            </div>
            <input
              type="text"
              value={newAreaDesc}
              onChange={(e) => setNewAreaDesc(e.target.value)}
              placeholder="Optional description"
              className="w-full rounded-md border border-border-strong bg-surface-elevated px-3 py-1.5 text-xs text-ink outline-none focus:border-accent"
            />
            <button
              type="submit"
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-md bg-accent px-3 py-2 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover"
            >
              <Plus className="h-3.5 w-3.5" />
              <span>Create life area</span>
            </button>
          </form>
        </div>

        {/* Right Detail Panel */}
        <div className="lg:col-span-8 space-y-6">
          {!selectedArea ? (
            <div className="rounded-lg border border-border bg-surface p-8 text-sm text-ink-muted">
              Select a life area to inspect its goals, projects, habits, and notes.
            </div>
          ) : (
            <>
              <div className="rounded-lg border border-border bg-surface p-6 shadow-[var(--shadow-paper)] flex items-start justify-between gap-4">
                <div className="space-y-1.5">
                  <div className="flex items-center gap-2.5">
                    <span
                      className="h-3 w-3 rounded-full"
                      style={{ backgroundColor: selectedArea.color }}
                    />
                    <h2 className="font-display text-3xl text-ink">{selectedArea.name}</h2>
                  </div>
                  <p className="text-sm text-ink-secondary">
                    {selectedArea.description || "No description added yet."}
                  </p>
                  <div className="flex flex-wrap gap-4 pt-2 font-mono text-xs text-ink-muted">
                    <span>{areaGoals.length} goals</span>
                    <span>{areaProjects.length} projects</span>
                    <span>{areaTasks.length} tasks</span>
                    <span>{areaHabits.length} habits</span>
                  </div>
                </div>
                {!selectedArea.is_default && (
                  <button
                    type="button"
                    onClick={() => void handleDeleteArea(selectedArea)}
                    className="rounded p-2 text-ink-muted hover:bg-danger-soft hover:text-danger"
                    title="Delete custom life area"
                    aria-label="Delete custom life area"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                )}
              </div>

              {/* Habits for this area */}
              <section className="rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-4">
                <h3 className="font-display text-2xl text-ink">Habits</h3>
                <form onSubmit={handleCreateHabit} className="flex gap-2">
                  <input
                    type="text"
                    value={habitName}
                    onChange={(e) => setHabitName(e.target.value)}
                    placeholder={`Add a habit for ${selectedArea.name}...`}
                    className="flex-1 rounded-md border border-border-strong bg-surface-elevated px-3 py-2 text-sm text-ink outline-none focus:border-accent"
                  />
                  <button
                    type="submit"
                    className="rounded-md bg-accent px-3.5 py-2 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover"
                  >
                    Add habit
                  </button>
                </form>

                {areaHabits.length === 0 ? (
                  <p className="text-xs text-ink-muted">
                    No habits linked to {selectedArea.name} yet.
                  </p>
                ) : (
                  <ul className="divide-y divide-border/80">
                    {areaHabits.map((h) => (
                      <li key={h.id} className="flex items-center justify-between py-2.5">
                        <button
                          type="button"
                          onClick={() => void handleToggleHabit(h)}
                          className="flex items-center gap-2.5 text-sm text-ink"
                        >
                          {h.completed_today ? (
                            <CheckCircle2 className="h-4 w-4 text-success" />
                          ) : (
                            <Circle className="h-4 w-4 text-ink-muted" />
                          )}
                          <span className={h.completed_today ? "line-through text-ink-muted" : ""}>
                            {h.name}
                          </span>
                        </button>
                        <div className="flex items-center gap-3">
                          <span className="font-mono text-[11px] text-ink-muted">
                            {h.streak_days}d streak · {h.completions_last_7_days}/7d
                          </span>
                          <button
                            type="button"
                            onClick={async () => {
                              await api.deleteHabit(h.id);
                              await loadAll();
                            }}
                            className="text-ink-muted hover:text-danger"
                            aria-label={`Delete ${h.name}`}
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              {/* Notes & Important Dates */}
              <section className="rounded-lg border border-border bg-surface p-5 shadow-[var(--shadow-paper)] space-y-4">
                <div className="flex items-center gap-2">
                  <StickyNote className="h-4 w-4 text-accent" />
                  <h3 className="font-display text-2xl text-ink">
                    Notes &amp; important dates
                  </h3>
                </div>

                <form onSubmit={handleCreateNote} className="space-y-3 rounded-md bg-canvas/70 p-4 border border-border">
                  <div className="grid gap-2.5 sm:grid-cols-[1fr_160px]">
                    <input
                      type="text"
                      required
                      value={noteTitle}
                      onChange={(e) => setNoteTitle(e.target.value)}
                      placeholder="Note or milestone date title"
                      className="rounded-md border border-border-strong bg-surface px-3 py-1.5 text-sm text-ink outline-none focus:border-accent"
                    />
                    <input
                      type="date"
                      value={noteDate}
                      onChange={(e) => setNoteDate(e.target.value)}
                      className="rounded-md border border-border-strong bg-surface px-2.5 py-1.5 font-mono text-xs text-ink"
                    />
                  </div>
                  <textarea
                    rows={2}
                    value={noteContent}
                    onChange={(e) => setNoteContent(e.target.value)}
                    placeholder="Details..."
                    className="w-full rounded-md border border-border-strong bg-surface px-3 py-1.5 text-sm text-ink outline-none focus:border-accent"
                  />
                  <div className="flex items-center justify-between">
                    <label className="inline-flex items-center gap-2 text-xs text-ink-secondary cursor-pointer">
                      <input
                        type="checkbox"
                        checked={isImportantDate}
                        onChange={(e) => setIsImportantDate(e.target.checked)}
                      />
                      <span>Mark as important date</span>
                    </label>
                    <button
                      type="submit"
                      className="rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-[#fffdf9] hover:bg-accent-hover"
                    >
                      Save note
                    </button>
                  </div>
                </form>

                {notes.length === 0 ? (
                  <p className="text-xs text-ink-muted">No notes or important dates yet.</p>
                ) : (
                  <ul className="space-y-2.5">
                    {notes.map((n) => (
                      <li
                        key={n.id}
                        className="flex items-start justify-between gap-3 rounded-md border border-border px-4 py-3"
                      >
                        <div className="space-y-1">
                          <div className="flex items-center gap-2">
                            <span className="text-sm font-semibold text-ink">{n.title}</span>
                            {n.is_important_date && (
                              <span className="inline-flex items-center gap-1 rounded-sm bg-signal-soft px-2 py-0.5 font-mono text-[10px] text-signal">
                                <Calendar className="h-3 w-3" />
                                {n.note_date || "Important"}
                              </span>
                            )}
                          </div>
                          {n.content && (
                            <p className="text-xs text-ink-secondary whitespace-pre-wrap">
                              {n.content}
                            </p>
                          )}
                        </div>
                        <button
                          type="button"
                          onClick={async () => {
                            await api.deleteAreaNote(selectedArea.id, n.id);
                            setNotes(await api.listAreaNotes(selectedArea.id));
                          }}
                          className="text-ink-muted hover:text-danger"
                          aria-label={`Delete note ${n.title}`}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </>
          )}
        </div>
      </div>

      <ToastStack
        toasts={toasts}
        onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))}
      />
    </div>
  );
}
