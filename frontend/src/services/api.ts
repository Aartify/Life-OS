import type {
  AdaptationEvent,
  AdaptationEventType,
  AdaptationTriggerResponse,
  CalendarEvent,
  CommitmentType,
  ConflictCheckResponse,
  Conversation,
  ConversationDetail,
  CopilotActionProposal,
  CopilotStatusResponse,
  DashboardSummary,
  EventType,
  Goal,
  GoalPriority,
  GoalStatus,
  Habit,
  HabitFrequency,
  HealthResponse,
  InsightsOverview,
  LifeArea,
  LifeAreaNote,
  MemoryCategory,
  Milestone,
  Project,
  ProjectStatus,
  RecurrenceRule,
  ScheduleProposal,
  SendMessageResponse,
  StructuredMemory,
  Task,
  TaskPriority,
  TaskStatus,
  TimeOfDay,
  User,
  UserPreferences,
  UserPreferencesUpdate,
  WeeklyReview,
} from "../types/api";

export function resolveApiBase(): string {
  const configured = import.meta.env.VITE_API_BASE_URL?.trim();
  if (!configured) {
    return "/api/v1";
  }
  const withScheme =
    configured.startsWith("/") || /^https?:\/\//i.test(configured)
      ? configured
      : `https://${configured}`;
  const normalized = withScheme.replace(/\/+$/, "");
  return normalized.endsWith("/api/v1") ? normalized : `${normalized}/api/v1`;
}

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(`${resolveApiBase()}${path}`, {
      ...options,
      headers,
      credentials: "include",
    });
  } catch (error) {
    if (!(error instanceof TypeError)) throw error;
    throw new ApiError(
      0,
      "Unable to reach the LifeOS API. Check your connection and API configuration.",
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get("content-type") ?? "";
  const isJson = contentType.includes("application/json");
  const payload = isJson ? await response.json() : await response.text();

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    if (isJson && payload && typeof payload === "object") {
      if (typeof payload.detail === "string") {
        message = payload.detail;
      } else if (Array.isArray(payload.detail) && payload.detail.length > 0) {
        const first = payload.detail[0];
        message = typeof first?.msg === "string" ? first.msg : message;
      }
    }
    throw new ApiError(response.status, message);
  }

  return payload as T;
}

export const api = {
  health: () => request<HealthResponse>("/health"),
  copilotStatus: () => request<CopilotStatusResponse>("/copilot/status"),

  // Auth & Users
  register: (body: {
    full_name: string;
    email: string;
    password: string;
    timezone: string;
  }) => request<User>("/auth/register", { method: "POST", body: JSON.stringify(body) }),

  login: (body: { email: string; password: string }) =>
    request<User>("/auth/login", { method: "POST", body: JSON.stringify(body) }),

  logout: () => request<void>("/auth/logout", { method: "POST" }),
  me: () => request<User>("/users/me"),
  updateMe: (body: { full_name?: string; email?: string }) =>
    request<User>("/users/me", { method: "PATCH", body: JSON.stringify(body) }),
  deleteMe: () => request<void>("/users/me", { method: "DELETE" }),
  getPreferences: () => request<UserPreferences>("/users/me/preferences"),
  updatePreferences: (body: UserPreferencesUpdate) =>
    request<UserPreferences>("/users/me/preferences", {
      method: "PATCH",
      body: JSON.stringify(body),
    }),

  // Dashboard
  getDashboardSummary: () => request<DashboardSummary>("/dashboard/summary"),

  // Life Areas & Notes
  listLifeAreas: (includeArchived = false) =>
    request<LifeArea[]>(`/life-areas?include_archived=${includeArchived}`),
  createLifeArea: (body: { name: string; description?: string; color?: string }) =>
    request<LifeArea>("/life-areas", { method: "POST", body: JSON.stringify(body) }),
  updateLifeArea: (
    id: string,
    body: { name?: string; description?: string; color?: string; is_archived?: boolean },
  ) => request<LifeArea>(`/life-areas/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteLifeArea: (id: string) =>
    request<void>(`/life-areas/${id}`, { method: "DELETE" }),

  listAreaNotes: (areaId: string) =>
    request<LifeAreaNote[]>(`/life-areas/${areaId}/notes`),
  createAreaNote: (
    areaId: string,
    body: {
      title: string;
      content: string;
      note_date?: string | null;
      is_important_date?: boolean;
    },
  ) =>
    request<LifeAreaNote>(`/life-areas/${areaId}/notes`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  deleteAreaNote: (areaId: string, noteId: string) =>
    request<void>(`/life-areas/${areaId}/notes/${noteId}`, { method: "DELETE" }),

  // Goals
  listGoals: (lifeAreaId?: string) =>
    request<Goal[]>(lifeAreaId ? `/goals?life_area_id=${lifeAreaId}` : "/goals"),
  createGoal: (body: {
    title: string;
    description?: string;
    life_area_id?: string | null;
    priority?: GoalPriority;
    target_date?: string | null;
  }) => request<Goal>("/goals", { method: "POST", body: JSON.stringify(body) }),
  updateGoal: (
    id: string,
    body: {
      title?: string;
      description?: string;
      life_area_id?: string | null;
      status?: GoalStatus;
      priority?: GoalPriority;
      target_date?: string | null;
    },
  ) => request<Goal>(`/goals/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteGoal: (id: string) => request<void>(`/goals/${id}`, { method: "DELETE" }),

  // Projects & Milestones
  listProjects: () => request<Project[]>("/projects"),
  createProject: (body: {
    name: string;
    description?: string;
    life_area_id?: string | null;
    goal_id?: string | null;
    status?: ProjectStatus;
    start_date?: string | null;
    deadline?: string | null;
  }) => request<Project>("/projects", { method: "POST", body: JSON.stringify(body) }),
  updateProject: (
    id: string,
    body: {
      name?: string;
      description?: string;
      life_area_id?: string | null;
      goal_id?: string | null;
      status?: ProjectStatus;
      start_date?: string | null;
      deadline?: string | null;
    },
  ) => request<Project>(`/projects/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteProject: (id: string) => request<void>(`/projects/${id}`, { method: "DELETE" }),

  createMilestone: (
    projectId: string,
    body: { title: string; description?: string; due_date?: string | null },
  ) =>
    request<Milestone>(`/projects/${projectId}/milestones`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  updateMilestone: (
    projectId: string,
    milestoneId: string,
    body: { title?: string; is_completed?: boolean; due_date?: string | null },
  ) =>
    request<Milestone>(`/projects/${projectId}/milestones/${milestoneId}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  deleteMilestone: (projectId: string, milestoneId: string) =>
    request<void>(`/projects/${projectId}/milestones/${milestoneId}`, {
      method: "DELETE",
    }),

  // Tasks & Dependencies
  listTasks: (filters?: { status?: string; project_id?: string; life_area_id?: string }) => {
    const params = new URLSearchParams();
    if (filters?.status) params.set("status", filters.status);
    if (filters?.project_id) params.set("project_id", filters.project_id);
    if (filters?.life_area_id) params.set("life_area_id", filters.life_area_id);
    const qs = params.toString();
    return request<Task[]>(qs ? `/tasks?${qs}` : "/tasks");
  },
  createTask: (body: {
    title: string;
    description?: string;
    priority?: TaskPriority;
    status?: TaskStatus;
    start_date?: string | null;
    due_date?: string | null;
    estimated_duration_minutes?: number | null;
    life_area_id?: string | null;
    project_id?: string | null;
    milestone_id?: string | null;
    recurrence_rule?: RecurrenceRule;
    dependency_ids?: string[];
  }) => request<Task>("/tasks", { method: "POST", body: JSON.stringify(body) }),
  updateTask: (
    id: string,
    body: Partial<{
      title: string;
      description: string | null;
      priority: TaskPriority;
      status: TaskStatus;
      start_date: string | null;
      due_date: string | null;
      estimated_duration_minutes: number | null;
      actual_duration_minutes: number | null;
      life_area_id: string | null;
      project_id: string | null;
      milestone_id: string | null;
      recurrence_rule: RecurrenceRule;
    }>,
  ) => request<Task>(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  completeTask: (id: string, actualDurationMinutes?: number) =>
    request<Task>(`/tasks/${id}/complete`, {
      method: "POST",
      body: JSON.stringify(
        actualDurationMinutes ? { actual_duration_minutes: actualDurationMinutes } : {},
      ),
    }),
  deleteTask: (id: string) => request<void>(`/tasks/${id}`, { method: "DELETE" }),
  addTaskDependency: (taskId: string, dependsOnTaskId: string) =>
    request<{ id: string }>(`/tasks/${taskId}/dependencies`, {
      method: "POST",
      body: JSON.stringify({ depends_on_task_id: dependsOnTaskId }),
    }),
  removeTaskDependency: (taskId: string, dependsOnTaskId: string) =>
    request<void>(`/tasks/${taskId}/dependencies/${dependsOnTaskId}`, {
      method: "DELETE",
    }),

  // Calendar
  listCalendarEvents: (startIso: string, endIso: string) => {
    const params = new URLSearchParams({ start: startIso, end: endIso });
    return request<CalendarEvent[]>(`/calendar/events?${params.toString()}`);
  },
  createCalendarEvent: (body: {
    title: string;
    description?: string;
    start_time: string;
    end_time: string;
    is_all_day?: boolean;
    commitment_type?: CommitmentType;
    event_type?: EventType;
    recurrence_rule?: RecurrenceRule;
    recurrence_end_date?: string | null;
    task_id?: string | null;
    life_area_id?: string | null;
  }) =>
    request<CalendarEvent>("/calendar/events", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  updateCalendarEvent: (
    id: string,
    body: {
      title?: string;
      description?: string | null;
      start_time?: string;
      end_time?: string;
      commitment_type?: CommitmentType;
      event_type?: EventType;
      recurrence_rule?: RecurrenceRule;
      is_completed?: boolean;
      confirm_fixed_move?: boolean;
    },
  ) =>
    request<CalendarEvent>(`/calendar/events/${id}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  deleteCalendarEvent: (id: string) =>
    request<void>(`/calendar/events/${id}`, { method: "DELETE" }),
  checkConflicts: (body: {
    start_time: string;
    end_time: string;
    exclude_event_id?: string;
    task_id?: string;
  }) =>
    request<ConflictCheckResponse>("/calendar/conflicts/check", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  // Habits
  listHabits: () => request<Habit[]>("/habits"),
  createHabit: (body: {
    name: string;
    description?: string;
    life_area_id?: string | null;
    frequency?: HabitFrequency;
    target_per_week?: number;
    preferred_time_of_day?: TimeOfDay;
  }) => request<Habit>("/habits", { method: "POST", body: JSON.stringify(body) }),
  logHabit: (habitId: string, body: { log_date?: string; completed: boolean }) =>
    request<Habit>(`/habits/${habitId}/logs`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  deleteHabit: (habitId: string) =>
    request<void>(`/habits/${habitId}`, { method: "DELETE" }),

  // Adaptive Planning Engine
  triggerAdaptation: (body: {
    event_type: AdaptationEventType;
    title?: string;
    description?: string;
    task_id?: string | null;
    event_id?: string | null;
    start_time?: string | null;
    end_time?: string | null;
    new_due_date?: string | null;
    extra_minutes?: number | null;
    horizon_days?: number;
  }) =>
    request<AdaptationTriggerResponse>("/adaptive/events", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listAdaptationEvents: () => request<AdaptationEvent[]>("/adaptive/events"),
  listProposals: (status?: string) =>
    request<ScheduleProposal[]>(
      status ? `/adaptive/proposals?status=${status}` : "/adaptive/proposals",
    ),
  approveProposal: (proposalId: string, changeIds?: string[]) =>
    request<ScheduleProposal>(`/adaptive/proposals/${proposalId}/approve`, {
      method: "POST",
      body: JSON.stringify(changeIds ? { change_ids: changeIds } : {}),
    }),
  rejectProposal: (proposalId: string, reason?: string) =>
    request<ScheduleProposal>(`/adaptive/proposals/${proposalId}/reject`, {
      method: "POST",
      body: JSON.stringify({ reason: reason || null }),
    }),

  // AI Copilot
  listConversations: () => request<Conversation[]>("/copilot/conversations"),
  createConversation: (title?: string) =>
    request<Conversation>("/copilot/conversations", {
      method: "POST",
      body: JSON.stringify({ title: title || "New conversation" }),
    }),
  getConversation: (conversationId: string) =>
    request<ConversationDetail>(`/copilot/conversations/${conversationId}`),
  deleteConversation: (conversationId: string) =>
    request<void>(`/copilot/conversations/${conversationId}`, {
      method: "DELETE",
    }),
  sendCopilotMessage: (conversationId: string, content: string) =>
    request<SendMessageResponse>(`/copilot/conversations/${conversationId}/messages`, {
      method: "POST",
      body: JSON.stringify({ content }),
    }),
  approveActionProposal: (proposalId: string) =>
    request<CopilotActionProposal>(`/copilot/action-proposals/${proposalId}/approve`, {
      method: "POST",
    }),
  rejectActionProposal: (proposalId: string, reason?: string) =>
    request<CopilotActionProposal>(`/copilot/action-proposals/${proposalId}/reject`, {
      method: "POST",
      body: JSON.stringify({ reason: reason || null }),
    }),

  // Memory & Insights (Phase 5)
  listMemories: () => request<StructuredMemory[]>("/memory"),
  createMemory: (body: { category: MemoryCategory; key: string; content: string }) =>
    request<StructuredMemory>("/memory", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  updateMemory: (
    id: string,
    body: { category?: MemoryCategory; key?: string; content?: string; is_active?: boolean },
  ) =>
    request<StructuredMemory>(`/memory/${id}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  deleteMemory: (id: string) => request<void>(`/memory/${id}`, { method: "DELETE" }),
  clearAllMemories: () => request<{ deleted_count: number }>("/memory", { method: "DELETE" }),

  getInsightsOverview: () => request<InsightsOverview>("/insights/overview"),
  getWeeklyReview: () => request<WeeklyReview>("/insights/weekly-review"),
};
