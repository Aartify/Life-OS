import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


DEFAULT_LIFE_AREAS: list[tuple[str, str, str]] = [
    ("Career", "#1B4D42", "Work, internships, interviews, and professional growth"),
    ("Education", "#2F5E7A", "Courses, assignments, study plans, and exams"),
    ("Health", "#3D7A5A", "Sleep, medical care, nutrition, and mental wellbeing"),
    ("Fitness", "#C25934", "Workouts, mobility, sports, and physical energy"),
    ("Finance", "#7A5C2E", "Budgeting, savings goals, bills, and financial planning"),
    ("Personal Development", "#5B4B7A", "Reading, skills, reflection, and creative craft"),
    ("Relationships", "#9E4B5A", "Family, friends, community, and important dates"),
    ("Personal Projects", "#3B5958", "Side projects, building, and independent experiments"),
    ("Lifestyle", "#6B655B", "Home, errands, routines, travel, and personal time"),
]


class LifeArea(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "life_areas"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    color: Mapped[str] = mapped_column(String(20), default="#1B4D42", nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    goals: Mapped[list["Goal"]] = relationship(
        "Goal",
        back_populates="life_area",
    )
    notes: Mapped[list["LifeAreaNote"]] = relationship(
        "LifeAreaNote",
        back_populates="life_area",
        cascade="all, delete-orphan",
    )


class LifeAreaNote(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "life_area_notes"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    life_area_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("life_areas.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    note_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_important_date: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    life_area: Mapped[LifeArea] = relationship("LifeArea", back_populates="notes")


class Goal(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "goals"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    life_area_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("life_areas.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="active", nullable=False)
    priority: Mapped[str] = mapped_column(String(16), default="medium", nullable=False)
    target_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    life_area: Mapped[LifeArea | None] = relationship("LifeArea", back_populates="goals")
    projects: Mapped[list["Project"]] = relationship("Project", back_populates="goal")


class Project(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "projects"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    life_area_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("life_areas.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    goal_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("goals.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="not_started", nullable=False)
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)

    goal: Mapped[Goal | None] = relationship("Goal", back_populates="projects")
    milestones: Mapped[list["Milestone"]] = relationship(
        "Milestone",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="Milestone.sort_order",
    )


class Milestone(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "milestones"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    project: Mapped[Project] = relationship("Project", back_populates="milestones")


from app.models.task import Task  # noqa: E402, F401
