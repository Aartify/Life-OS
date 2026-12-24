"""SQLAlchemy ORM models registered here for Alembic discovery."""

from app.models.life import Goal, LifeArea, LifeAreaNote, Milestone, Project
from app.models.task import CalendarEvent, Habit, HabitLog, Task, TaskDependency
from app.models.user import User, UserPreferences

__all__ = [
    "User",
    "UserPreferences",
    "LifeArea",
    "LifeAreaNote",
    "Goal",
    "Project",
    "Milestone",
    "Task",
    "TaskDependency",
    "CalendarEvent",
    "Habit",
    "HabitLog",
]
