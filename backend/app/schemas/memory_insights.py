from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.life import GoalRead, ProjectRead

MemoryCategory = Literal[
    "preference",
    "decision",
    "goal_context",
    "feedback",
    "ongoing_context",
]


def _clean_text(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Value cannot be blank.")
    return cleaned


class StructuredMemoryCreate(BaseModel):
    category: MemoryCategory = "preference"
    key: str = Field(min_length=1, max_length=140)
    content: str = Field(min_length=1, max_length=1000)

    @field_validator("key", "content")
    @classmethod
    def strip_fields(cls, value: str) -> str:
        return _clean_text(value)


class StructuredMemoryUpdate(BaseModel):
    category: MemoryCategory | None = None
    key: str | None = Field(default=None, min_length=1, max_length=140)
    content: str | None = Field(default=None, min_length=1, max_length=1000)
    is_active: bool | None = None

    @field_validator("key", "content")
    @classmethod
    def strip_fields(cls, value: str | None) -> str | None:
        return _clean_text(value) if value is not None else None


class StructuredMemoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    category: str
    key: str
    content: str
    source: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


# Insights & Weekly Review


class TimeCalibrationItem(BaseModel):
    task_id: UUID
    title: str
    estimated_minutes: int
    actual_minutes: int
    variance_minutes: int


class PlannedVsActualSummary(BaseModel):
    compared_task_count: int
    total_estimated_minutes: int
    total_actual_minutes: int
    accuracy_percent: int | None
    recent_comparisons: list[TimeCalibrationItem]


class WorkloadByAreaItem(BaseModel):
    life_area_id: UUID | None
    name: str
    color: str
    open_tasks: int
    completed_tasks_30d: int
    estimated_open_minutes: int


class HabitConsistencyItem(BaseModel):
    habit_id: UUID
    name: str
    streak_days: int
    completions_7d: int
    completions_30d: int
    consistency_percent_30d: int


class PostponedTaskItem(BaseModel):
    task_id: UUID
    title: str
    priority: str
    postpone_count: int
    due_date: date | None


class DeadlineItem(BaseModel):
    kind: Literal["task", "project", "important_date"]
    item_id: UUID
    title: str
    due_date: date
    days_remaining: int
    is_overdue: bool


class InsightsOverviewResponse(BaseModel):
    as_of_date: date
    completed_today: int
    completed_this_week: int
    completed_this_month: int
    open_tasks_count: int
    overdue_tasks_count: int
    planned_vs_actual: PlannedVsActualSummary
    goals: list[GoalRead]
    projects: list[ProjectRead]
    habit_consistency: list[HabitConsistencyItem]
    workload_by_area: list[WorkloadByAreaItem]
    frequently_postponed: list[PostponedTaskItem]
    upcoming_deadlines: list[DeadlineItem]


class WeeklyCompletedItem(BaseModel):
    kind: Literal["task", "milestone"]
    title: str
    completed_at: datetime


class WeeklyConflictItem(BaseModel):
    kind: Literal["calendar_overlap", "adaptation_event", "rejected_proposal"]
    title: str
    detail: str
    occurred_at: datetime


class WeeklyReviewResponse(BaseModel):
    week_start: date
    week_end: date
    completed_items: list[WeeklyCompletedItem]
    unfinished_items: list[PostponedTaskItem]
    progressed_goals: list[GoalRead]
    approaching_deadlines: list[DeadlineItem]
    scheduling_conflicts: list[WeeklyConflictItem]
    next_week_recommendations: list[str]
