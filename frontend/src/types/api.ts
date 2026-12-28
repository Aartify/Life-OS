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

// Phase 3 — Adaptive Planning Engine

export type AdaptationEventType =
  | "missed_task"
  | "duration_overrun"
  | "deadline_changed"
  | "meeting_cancelled"
  | "new_commitment"
  | "user_unavailable"
  | "milestone_changed"
  | "dependency_changed"
  | "manual_replan";

export interface ScheduleChange {
  id: string;
  proposal_id: string;
  change_type: "move" | "defer" | "keep" | "create_block" | "unschedule";
  target_type: "calendar_event" | "task";
  target_id: string | null;
  title: string;
  reason: string;
  original_start: string | null;
  original_end: string | null;
  proposed_start: string | null;
  proposed_end: string | null;
  commitment_type: CommitmentType;
  status: string;
}

export interface ScheduleProposal {
  id: string;
  user_id: string;
  adaptation_event_id: string;
  status: "pending" | "approved" | "rejected" | "partially_approved";
  summary: string;
  reasoning: string;
  score: number;
  score_breakdown: Record<string, number>;
  rejection_reason: string | null;
  reviewed_at: string | null;
  created_at: string;
  changes: ScheduleChange[];
}

export interface AdaptationEvent {
  id: string;
  user_id: string;
  event_type: AdaptationEventType;
  title: string;
  description: string | null;
  severity: string;
  payload: Record<string, unknown>;
  impact_summary: {
    affected_task_ids?: string[];
    displaced_flexible_event_ids?: string[];
    fixed_event_conflicts?: string[];
    deadline_risks?: string[];
    summary?: string;
  };
  status: string;
  created_at: string;
}

export interface AdaptationTriggerResponse {
  adaptation_needed: boolean;
  message: string;
  event: AdaptationEvent;
  proposal: ScheduleProposal | null;
}

// Phase 4 — AI Copilot

export interface CopilotActionProposal {
  id: string;
  message_id: string;
  action_type: "create_tasks" | "break_down_goal";
  title: string;
  reasoning: string;
  payload: {
    tasks?: Array<{
      title: string;
      description?: string;
      priority?: string;
      estimated_duration_minutes?: number;
      due_date?: string | null;
    }>;
    goal_title?: string;
    project_name?: string;
    milestones?: string[];
  };
  status: "pending" | "approved" | "rejected";
  rejection_reason: string | null;
  reviewed_at: string | null;
  created_at: string;
}

export interface CopilotMessage {
  id: string;
  conversation_id: string;
  role: "user" | "assistant";
  content: string;
  intent: string | null;
  schedule_proposal_id: string | null;
  schedule_proposal: ScheduleProposal | null;
  action_proposals: CopilotActionProposal[];
  created_at: string;
}

export interface Conversation {
  id: string;
  user_id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail extends Conversation {
  messages: CopilotMessage[];
}

export interface SendMessageResponse {
  user_message: CopilotMessage;
  assistant_message: CopilotMessage;
}

// Phase 5 — Memory & Insights

export type MemoryCategory =
  | "preference"
  | "decision"
  | "goal_context"
  | "feedback"
  | "ongoing_context";

export interface StructuredMemory {
  id: string;
  user_id: string;
  category: MemoryCategory;
  key: string;
  content: string;
  source: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TimeCalibrationItem {
  task_id: string;
  title: string;
  estimated_minutes: number;
  actual_minutes: number;
  variance_minutes: number;
}

export interface WorkloadByAreaItem {
  life_area_id: string | null;
  name: string;
  color: string;
  open_tasks: number;
  completed_tasks_30d: number;
  estimated_open_minutes: number;
}

export interface HabitConsistencyItem {
  habit_id: string;
  name: string;
  streak_days: number;
  completions_7d: number;
  completions_30d: number;
  consistency_percent_30d: number;
}

export interface PostponedTaskItem {
  task_id: string;
  title: string;
  priority: string;
  postpone_count: number;
  due_date: string | null;
}

export interface DeadlineItem {
  kind: "task" | "project" | "important_date";
  item_id: string;
  title: string;
  due_date: string;
  days_remaining: number;
  is_overdue: boolean;
}

export interface InsightsOverview {
  as_of_date: string;
  completed_today: number;
  completed_this_week: number;
  completed_this_month: number;
  open_tasks_count: number;
  overdue_tasks_count: number;
  planned_vs_actual: {
    compared_task_count: number;
    total_estimated_minutes: number;
    total_actual_minutes: number;
    accuracy_percent: number | null;
    recent_comparisons: TimeCalibrationItem[];
  };
  goals: Goal[];
  projects: Project[];
  habit_consistency: HabitConsistencyItem[];
  workload_by_area: WorkloadByAreaItem[];
  frequently_postponed: PostponedTaskItem[];
  upcoming_deadlines: DeadlineItem[];
}

export interface WeeklyReview {
  week_start: string;
  week_end: string;
  completed_items: Array<{
    kind: "task" | "milestone";
    title: string;
    completed_at: string;
  }>;
  unfinished_items: PostponedTaskItem[];
  progressed_goals: Goal[];
  approaching_deadlines: DeadlineItem[];
  scheduling_conflicts: Array<{
    kind: "calendar_overlap" | "adaptation_event" | "rejected_proposal";
    title: string;
    detail: string;
    occurred_at: string;
  }>;
  next_week_recommendations: string[];
}
