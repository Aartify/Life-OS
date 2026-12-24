from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

GoalStatus = Literal["active", "paused", "completed", "archived"]
GoalPriority = Literal["low", "medium", "high", "critical"]
ProjectStatus = Literal["not_started", "in_progress", "completed", "on_hold", "archived"]


def _strip_required(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("Value cannot be blank.")
    return cleaned


class LifeAreaCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str | None = None
    color: str = Field(default="#1B4D42", max_length=20)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _strip_required(value)


class LifeAreaUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = None
    color: str | None = Field(default=None, max_length=20)
    is_archived: bool | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None


class LifeAreaRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    name: str
    description: str | None
    color: str
    is_default: bool
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    goal_count: int = 0
    project_count: int = 0
    open_task_count: int = 0
    habit_count: int = 0
    progress_percent: int = 0


class LifeAreaNoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    content: str = ""
    note_date: date | None = None
    is_important_date: bool = False

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return _strip_required(value)


class LifeAreaNoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)
    content: str | None = None
    note_date: date | None = None
    is_important_date: bool | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None


class LifeAreaNoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    life_area_id: UUID
    title: str
    content: str
    note_date: date | None
    is_important_date: bool
    created_at: datetime
    updated_at: datetime


class GoalCreate(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    description: str | None = None
    life_area_id: UUID | None = None
    status: GoalStatus = "active"
    priority: GoalPriority = "medium"
    target_date: date | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return _strip_required(value)


class GoalUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=180)
    description: str | None = None
    life_area_id: UUID | None = None
    status: GoalStatus | None = None
    priority: GoalPriority | None = None
    target_date: date | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None


class GoalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    life_area_id: UUID | None
    title: str
    description: str | None
    status: GoalStatus
    priority: GoalPriority
    target_date: date | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    project_count: int = 0
    task_count: int = 0
    completed_task_count: int = 0
    progress_percent: int = 0


class MilestoneCreate(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    description: str | None = None
    due_date: date | None = None
    sort_order: int = 0

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return _strip_required(value)


class MilestoneUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=180)
    description: str | None = None
    due_date: date | None = None
    is_completed: bool | None = None
    sort_order: int | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None


class MilestoneRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    title: str
    description: str | None
    due_date: date | None
    is_completed: bool
    completed_at: datetime | None
    sort_order: int
    created_at: datetime
    updated_at: datetime


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    description: str | None = None
    life_area_id: UUID | None = None
    goal_id: UUID | None = None
    status: ProjectStatus = "not_started"
    start_date: date | None = None
    deadline: date | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _strip_required(value)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=180)
    description: str | None = None
    life_area_id: UUID | None = None
    goal_id: UUID | None = None
    status: ProjectStatus | None = None
    start_date: date | None = None
    deadline: date | None = None

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        return _strip_required(value) if value is not None else None


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    life_area_id: UUID | None
    goal_id: UUID | None
    name: str
    description: str | None
    status: ProjectStatus
    start_date: date | None
    deadline: date | None
    created_at: datetime
    updated_at: datetime
    milestones: list[MilestoneRead] = []
    task_count: int = 0
    completed_task_count: int = 0
    progress_percent: int = 0
