import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONType, TimestampMixin, UUIDPrimaryKeyMixin


class AdaptationEvent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "adaptation_events"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    event_type: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(String(16), default="medium", nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict, nullable=False)
    impact_summary: Mapped[dict[str, Any]] = mapped_column(
        JSONType,
        default=dict,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(24), default="detected", nullable=False)

    proposals: Mapped[list["ScheduleProposal"]] = relationship(
        "ScheduleProposal",
        back_populates="adaptation_event",
        cascade="all, delete-orphan",
    )


class ScheduleProposal(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "schedule_proposals"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    adaptation_event_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("adaptation_events.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False)
    summary: Mapped[str] = mapped_column(String(280), nullable=False)
    reasoning: Mapped[str] = mapped_column(Text, nullable=False)
    score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    score_breakdown: Mapped[dict[str, Any]] = mapped_column(
        JSONType,
        default=dict,
        nullable=False,
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    adaptation_event: Mapped[AdaptationEvent] = relationship(
        "AdaptationEvent",
        back_populates="proposals",
    )
    changes: Mapped[list["ScheduleChange"]] = relationship(
        "ScheduleChange",
        back_populates="proposal",
        cascade="all, delete-orphan",
    )


class ScheduleChange(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "schedule_changes"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    proposal_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("schedule_proposals.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    change_type: Mapped[str] = mapped_column(String(24), nullable=False)
    target_type: Mapped[str] = mapped_column(String(24), nullable=False)
    target_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    original_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    original_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    proposed_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    proposed_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    commitment_type: Mapped[str] = mapped_column(String(16), default="flexible", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False)

    proposal: Mapped[ScheduleProposal] = relationship(
        "ScheduleProposal",
        back_populates="changes",
    )
