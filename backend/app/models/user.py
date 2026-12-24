import uuid
from typing import Any

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, JSONType, TimestampMixin, UUIDPrimaryKeyMixin


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    preferences: Mapped["UserPreferences"] = relationship(
        "UserPreferences",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )


class UserPreferences(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "user_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    timezone: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)
    work_start_time: Mapped[str] = mapped_column(String(5), default="09:00", nullable=False)
    work_end_time: Mapped[str] = mapped_column(String(5), default="17:00", nullable=False)
    daily_focus_minutes: Mapped[int] = mapped_column(Integer, default=240, nullable=False)
    rest_buffer_minutes: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    protected_rest_start: Mapped[str | None] = mapped_column(
        String(5),
        default="21:00",
        nullable=True,
    )
    protected_rest_end: Mapped[str | None] = mapped_column(
        String(5),
        default="07:00",
        nullable=True,
    )
    week_starts_on: Mapped[str] = mapped_column(String(10), default="monday", nullable=False)
    planning_style: Mapped[str] = mapped_column(String(20), default="balanced", nullable=False)
    unavailable_windows: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONType,
        default=list,
        nullable=False,
    )

    user: Mapped[User] = relationship("User", back_populates="preferences")
