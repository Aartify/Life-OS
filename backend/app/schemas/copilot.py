from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.adaptive import ScheduleProposalRead


class ConversationCreate(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=200)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        return cleaned or "New conversation"


class CopilotActionProposalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    message_id: UUID
    action_type: Literal["create_tasks", "break_down_goal"]
    title: str
    reasoning: str
    payload: dict[str, Any]
    status: Literal["pending", "approved", "rejected"]
    rejection_reason: str | None
    reviewed_at: datetime | None
    created_at: datetime


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    conversation_id: UUID
    role: Literal["user", "assistant"]
    content: str
    intent: str | None
    schedule_proposal_id: UUID | None
    schedule_proposal: ScheduleProposalRead | None = None
    action_proposals: list[CopilotActionProposalRead] = []
    created_at: datetime


class ConversationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    title: str
    created_at: datetime
    updated_at: datetime


class ConversationDetailRead(ConversationRead):
    messages: list[MessageRead] = []


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def clean_content(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be blank.")
        return cleaned


class SendMessageResponse(BaseModel):
    user_message: MessageRead
    assistant_message: MessageRead


class ActionRejectRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=500)
