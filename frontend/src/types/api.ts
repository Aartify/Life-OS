export type DayOfWeek =
  | "monday"
  | "tuesday"
  | "wednesday"
  | "thursday"
  | "friday"
  | "saturday"
  | "sunday";

export type PlanningStyle = "balanced" | "focused" | "relaxed";

export interface UnavailableWindow {
  day_of_week: DayOfWeek;
  start_time: string;
  end_time: string;
  label: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface UserPreferences {
  id: string;
  user_id: string;
  timezone: string;
  work_start_time: string;
  work_end_time: string;
  daily_focus_minutes: number;
  rest_buffer_minutes: number;
  protected_rest_start: string | null;
  protected_rest_end: string | null;
  week_starts_on: "monday" | "sunday";
  planning_style: PlanningStyle;
  unavailable_windows: UnavailableWindow[];
  updated_at: string;
}

export interface UserPreferencesUpdate {
  timezone?: string;
  work_start_time?: string;
  work_end_time?: string;
  daily_focus_minutes?: number;
  rest_buffer_minutes?: number;
  protected_rest_start?: string | null;
  protected_rest_end?: string | null;
  week_starts_on?: "monday" | "sunday";
  planning_style?: PlanningStyle;
  unavailable_windows?: UnavailableWindow[];
}

export interface HealthResponse {
  status: "ok" | "degraded";
  service: string;
  environment: string;
  database: "connected" | "unreachable";
}

export interface CopilotStatusResponse {
  configured: boolean;
  provider: string;
  model: string | null;
  message: string;
}

// Phase 2 — Life Context & Core Management

export interface LifeArea {
  id: string;
  user_id: string;
  name: string;
  description: string | null;
  color: string;
  is_default: boolean;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
  goal_count: number;
  project_count: number;
  open_task_count: number;
  habit_count: number;
  progress_percent: number;
}

export interface LifeAreaNote {
  id: string;
  life_area_id: string;
  title: string;
  content: string;
  note_date: string | null;
  is_important_date: boolean;
  created_at: string;
  updated_at: string;
}

export type GoalStatus = "active" | "paused" | "completed" | "archived";
export type GoalPriority = "low" | "medium" | "high" | "critical";

export interface Goal {
  id: string;
  user_id: string;
  life_area_id: string | null;
  title: string;
  description: string | null;
  status: GoalStatus;
  priority: GoalPriority;
  target_date: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
  project_count: number;
  task_count: number;
  completed_task_count: number;
  progress_percent: number;
}

export type ProjectStatus =
  | "not_started"
  | "in_progress"
  | "completed"
  | "on_hold"
  | "archived";

export interface Milestone {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  due_date: string | null;
  is_completed: boolean;
  completed_at: string | null;
  sort_order: number;
  created_at: string;
  updated_at: string;
}

export interface Project {
  id: string;
  user_id: string;
  life_area_id: string | null;
  goal_id: string | null;
  name: string;
  description: string | null;
  status: ProjectStatus;
  start_date: string | null;
  deadline: string | null;
  created_at: string;
  updated_at: string;
  milestones: Milestone[];
  task_count: number;
  completed_task_count: number;
  progress_percent: number;
}

export type TaskPriority = "low" | "medium" | "high" | "urgent";
export type TaskStatus =
  | "inbox"
  | "not_started"
  | "in_progress"
  | "completed"
  | "deferred"
  | "cancelled";
export type RecurrenceRule = "none" | "daily" | "weekdays" | "weekly" | "monthly";

export interface Task {
  id: string;
  user_id: string;
  life_area_id: string | null;
  project_id: string | null;
  milestone_id: string | null;
  title: string;
  description: string | null;
  priority: TaskPriority;
  status: TaskStatus;
  start_date: string | null;
  due_date: string | null;
  estimated_duration_minutes: number | null;
  actual_duration_minutes: number | null;
  scheduled_start: string | null;
  scheduled_end: string | null;
  recurrence_rule: RecurrenceRule;
  postpone_count: number;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
  dependency_ids: string[];
  blocked_by_count: number;
}

export type CommitmentType = "fixed" | "flexible";
export type EventType = "event" | "task_block" | "rest" | "unavailable";

export interface ConflictItem {
  kind:
    | "event_overlap"
    | "unavailable_window"
    | "protected_rest"
    | "dependency_order"
    | "fixed_commitment";
  severity: "warning" | "error";
  message: string;
  conflicting_event_id: string | null;
}

export interface ConflictCheckResponse {
  has_conflicts: boolean;
  conflicts: ConflictItem[];
}

export interface CalendarEvent {
  id: string;
  source_event_id: string | null;
  is_occurrence: boolean;
  user_id: string;
  task_id: string | null;
  life_area_id: string | null;
  title: string;
  description: string | null;
  start_time: string;
  end_time: string;
  is_all_day: boolean;
  commitment_type: CommitmentType;
  event_type: EventType;
  recurrence_rule: RecurrenceRule;
  recurrence_end_date: string | null;
  is_completed: boolean;
  conflicts: ConflictItem[];
  created_at: string;
  updated_at: string;
}

export type HabitFrequency = "daily" | "weekdays" | "weekly";
export type TimeOfDay = "morning" | "afternoon" | "evening" | "anytime";

export interface Habit {
  id: string;
  user_id: string;
  life_area_id: string | null;
  name: string;
  description: string | null;
  frequency: HabitFrequency;
  target_per_week: number;
  preferred_time_of_day: TimeOfDay;
  is_active: boolean;
  completed_today: boolean;
  streak_days: number;
  completions_last_7_days: number;
  created_at: string;
  updated_at: string;
}

export interface DailyProgressStats {
  tasks_completed_today: number;
  tasks_due_today: number;
  overdue_count: number;
  pending_count: number;
  scheduled_minutes_today: number;
  habits_completed_today: number;
  habits_total_active: number;
}

export interface DashboardSummary {
  today_date: string;
  today_schedule: CalendarEvent[];
  upcoming_events: CalendarEvent[];
  top_priorities: Task[];
  overdue_tasks: Task[];
  pending_tasks: Task[];
  goals: Goal[];
  projects: Project[];
  habits: Habit[];
  daily_progress: DailyProgressStats;
}
