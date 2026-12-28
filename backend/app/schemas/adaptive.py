from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

AdaptationEventType = Literal[
    "missed_task",
    "duration_overrun",
    "deadline_changed",
    "meeting_cancelled",
    "new_commitment",
    "user_unavailable",
    "milestone_changed",
    "dependency_changed",
    "manual_replan",
]

AdaptationSeverity = Literal["low", "medium", "high"]
ProposalStatus = Literal["pending", "approved", "rejected", "partially_approved"]
ChangeType = Literal["move", "defer", "keep", "create_block", "unschedule"]


class AdaptationTriggerRequest(BaseModel):
    event_type: AdaptationEventType
    title: str | None = Field(default=None, max_length=220)
    description: str | None = None
    task_id: UUID | None = None
    event_id: UUID | None = None
    project_id: UUID | None = None
    milestone_id: UUID | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    new_due_date: date | None = None
    extra_minutes: int | None = Field(default=None, ge=1, le=720)
    horizon_days: int = Field(default=5, ge=1, le=14)
    reference_time: datetime | None = None


class ScheduleChangeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    proposal_id: UUID
    change_type: str
    target_type: str
    target_id: UUID | None
    title: str
    reason: str
    original_start: datetime | None
    original_end: datetime | None
    proposed_start: datetime | None
    proposed_end: datetime | None
    commitment_type: str
    status: str


class ScheduleProposalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    adaptation_event_id: UUID
    status: str
    summary: str
    reasoning: str
    score: float
    score_breakdown: dict[str, Any]
    rejection_reason: str | None
    reviewed_at: datetime | None
    created_at: datetime
    changes: list[ScheduleChangeRead] = []


class AdaptationEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    event_type: str
    title: str
    description: str | None
    severity: str
    payload: dict[str, Any]
    impact_summary: dict[str, Any]
    status: str
    created_at: datetime


class AdaptationTriggerResponse(BaseModel):
    adaptation_needed: bool
    message: str
    event: AdaptationEventRead
    proposal: ScheduleProposalRead | None = None


class ProposalApproveRequest(BaseModel):
    change_ids: list[UUID] | None = None


class ProposalRejectRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)
