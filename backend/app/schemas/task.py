from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.life import GoalRead, ProjectRead

TaskPriority = Literal["low", "medium", "high", "urgent"]
TaskStatus = Literal[
    "inbox",
    "not_started",
    "in_progress",
    "completed",
    "deferred",
    "cancelled",
]
RecurrenceRule = Literal["none", "daily", "weekdays", "weekly", "monthly"]
CommitmentType = Literal["fixed", "flexible"]
EventType = Literal["event", "task_block", "rest", "unavailable"]
HabitFrequency = Literal["daily", "weekdays", "weekly"]
TimeOfDay = Literal["morning", "afternoon", "evening", "anytime"]


def _strip_required(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Title cannot be blank.")
    return cleaned


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=220)
    description: str | None = None
    priority: TaskPriority = "medium"
    status: TaskStatus = "not_started"
    start_date: date | None = None
    due_date: date | None = None
    estimated_duration_minutes: int | None = Field(default=None, ge=5, le=1440)
    actual_duration_minutes: int | None = Field(default=None, ge=1, le=2880)
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    life_area_id: UUID | None = None
    project_id: UUID | None = None
    milestone_id: UUID | None = None
    recurrence_rule: RecurrenceRule = "none"
    dependency_ids: list[UUID] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return _strip_required(value)

    @model_validator(mode="after")
    def check_schedule_range(self) -> "TaskCreate":
        if (
            self.scheduled_start is not None
            and self.scheduled_end is not None
            and self.scheduled_end <= self.scheduled_start
        ):
            raise ValueError("scheduled_end must be after scheduled_start.")
        return self


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=220)
    description: str | None = None
    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    start_date: date | None = None
    due_date: date | None = None
    estimated_duration_minutes: int | None = Field(default=None, ge=5, le=1440)
    actual_duration_minutes: int | None = Field(default=None, ge=1, le=2880)
    scheduled_start: datetime | None = None
    scheduled_end: datetime | None = None
    life_area_id: UUID | None = None
    project_id: UUID | None = None
    milestone_id: UUID | None = None
    recurrence_rule: RecurrenceRule | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None


class TaskCompleteRequest(BaseModel):
    actual_duration_minutes: int | None = Field(default=None, ge=1, le=2880)


class TaskDependencyCreate(BaseModel):
    depends_on_task_id: UUID


class TaskDependencyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    task_id: UUID
    depends_on_task_id: UUID


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    life_area_id: UUID | None
    project_id: UUID | None
    milestone_id: UUID | None
    title: str
    description: str | None
    priority: TaskPriority
    status: TaskStatus
    start_date: date | None
    due_date: date | None
    estimated_duration_minutes: int | None
    actual_duration_minutes: int | None
    scheduled_start: datetime | None
    scheduled_end: datetime | None
    recurrence_rule: RecurrenceRule
    postpone_count: int
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    dependency_ids: list[UUID] = []
    blocked_by_count: int = 0


class ConflictItem(BaseModel):
    kind: Literal[
        "event_overlap",
        "unavailable_window",
        "protected_rest",
        "dependency_order",
        "fixed_commitment",
    ]
    severity: Literal["warning", "error"]
    message: str
    conflicting_event_id: UUID | None = None


class ConflictCheckRequest(BaseModel):
    start_time: datetime
    end_time: datetime
    exclude_event_id: UUID | None = None
    task_id: UUID | None = None

    @model_validator(mode="after")
    def validate_range(self) -> "ConflictCheckRequest":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time.")
        return self


class ConflictCheckResponse(BaseModel):
    has_conflicts: bool
    conflicts: list[ConflictItem]


class CalendarEventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=220)
    description: str | None = None
    start_time: datetime
    end_time: datetime
    is_all_day: bool = False
    commitment_type: CommitmentType = "flexible"
    event_type: EventType = "event"
    recurrence_rule: RecurrenceRule = "none"
    recurrence_end_date: date | None = None
    task_id: UUID | None = None
    life_area_id: UUID | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return _strip_required(value)

    @model_validator(mode="after")
    def validate_range(self) -> "CalendarEventCreate":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time.")
        return self


class CalendarEventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=220)
    description: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    is_all_day: bool | None = None
    commitment_type: CommitmentType | None = None
    event_type: EventType | None = None
    recurrence_rule: RecurrenceRule | None = None
    recurrence_end_date: date | None = None
    task_id: UUID | None = None
    life_area_id: UUID | None = None
    is_completed: bool | None = None
    confirm_fixed_move: bool = False

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None


class CalendarEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_event_id: UUID | None = None
    is_occurrence: bool = False
    user_id: UUID
    task_id: UUID | None
    life_area_id: UUID | None
    title: str
    description: str | None
    start_time: datetime
    end_time: datetime
    is_all_day: bool
    commitment_type: CommitmentType
    event_type: EventType
    recurrence_rule: RecurrenceRule
    recurrence_end_date: date | None
    is_completed: bool
    conflicts: list[ConflictItem] = []
    created_at: datetime
    updated_at: datetime


class HabitCreate(BaseModel):
    name: str = Field(min_length=1, max_length=140)
    description: str | None = None
    life_area_id: UUID | None = None
    frequency: HabitFrequency = "daily"
    target_per_week: int = Field(default=7, ge=1, le=7)
    preferred_time_of_day: TimeOfDay = "anytime"

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _strip_required(value)


class HabitUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=140)
    description: str | None = None
    life_area_id: UUID | None = None
    frequency: HabitFrequency | None = None
    target_per_week: int | None = Field(default=None, ge=1, le=7)
    preferred_time_of_day: TimeOfDay | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None


class HabitLogRequest(BaseModel):
    log_date: date | None = None
    completed: bool = True
    notes: str | None = None


class HabitRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    life_area_id: UUID | None
    name: str
    description: str | None
    frequency: HabitFrequency
    target_per_week: int
    preferred_time_of_day: TimeOfDay
    is_active: bool
    completed_today: bool = False
    streak_days: int = 0
    completions_last_7_days: int = 0
    created_at: datetime
    updated_at: datetime


class DailyProgressStats(BaseModel):
    tasks_completed_today: int
    tasks_due_today: int
    overdue_count: int
    pending_count: int
    scheduled_minutes_today: int
    habits_completed_today: int
    habits_total_active: int


class DashboardSummaryResponse(BaseModel):
    today_date: date
    today_schedule: list[CalendarEventRead]
    upcoming_events: list[CalendarEventRead]
    top_priorities: list[TaskRead]
    overdue_tasks: list[TaskRead]
    pending_tasks: list[TaskRead]
    goals: list[GoalRead]
    projects: list[ProjectRead]
    habits: list[HabitRead]
    daily_progress: DailyProgressStats
