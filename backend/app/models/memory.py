import uuid

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class StructuredMemory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "structured_memories"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    category: Mapped[str] = mapped_column(
        String(32),
        default="preference",
        nullable=False,
    )  # preference | decision | goal_context | feedback | ongoing_context
    key: Mapped[str] = mapped_column(String(140), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(
        String(32),
        default="manual",
        nullable=False,
    )  # manual | copilot | adaptive_feedback
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
