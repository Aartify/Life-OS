from datetime import date, datetime, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.task import Habit
from app.repositories.life_repository import LifeRepository
from app.repositories.task_calendar_repository import TaskCalendarRepository
from app.repositories.user_repository import UserRepository
from app.schemas.task import HabitCreate, HabitLogRequest, HabitRead, HabitUpdate


def local_today(db: Session, user_id: UUID) -> date:
    prefs = UserRepository(db).get_preferences(user_id)
    tz_name = prefs.timezone if prefs and prefs.timezone else "UTC"
    try:
        zone = ZoneInfo(tz_name)
    except Exception:
        zone = ZoneInfo("UTC")
    return datetime.now(timezone.utc).astimezone(zone).date()


class HabitService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = TaskCalendarRepository(db)
        self.life_repo = LifeRepository(db)

    def _enrich_habit(self, habit: Habit, today: date) -> HabitRead:
        completed_dates = {log.log_date for log in (habit.logs or []) if log.completed}
        completed_today = today in completed_dates

        streak = 0
        cursor = today if completed_today else today - timedelta(days=1)
        while cursor in completed_dates:
            streak += 1
            cursor -= timedelta(days=1)

        seven_days_ago = today - timedelta(days=6)
        last_7 = sum(1 for d in completed_dates if seven_days_ago <= d <= today)

        read = HabitRead.model_validate(habit)
        read.completed_today = completed_today
        read.streak_days = streak
        read.completions_last_7_days = last_7
        return read

    def list_habits(self, user_id: UUID, include_inactive: bool = False) -> list[HabitRead]:
        today = local_today(self.db, user_id)
        habits = self.repo.list_habits(user_id, include_inactive=include_inactive)
        return [self._enrich_habit(h, today) for h in habits]

    def get_habit_or_404(self, user_id: UUID, habit_id: UUID) -> Habit:
        habit = self.repo.get_habit(user_id, habit_id)
        if habit is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Habit not found.")
        return habit

    def create_habit(self, user_id: UUID, payload: HabitCreate) -> HabitRead:
        if payload.life_area_id is not None:
            if self.life_repo.get_life_area(user_id, payload.life_area_id) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Life area not found.")
        habit = self.repo.create_habit(user_id, **payload.model_dump())
        today = local_today(self.db, user_id)
        return self._enrich_habit(habit, today)

    def update_habit(self, user_id: UUID, habit_id: UUID, payload: HabitUpdate) -> HabitRead:
        habit = self.get_habit_or_404(user_id, habit_id)
        updates = payload.model_dump(exclude_unset=True)
        if updates.get("life_area_id") is not None:
            if self.life_repo.get_life_area(user_id, updates["life_area_id"]) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Life area not found.")
        updated = self.repo.update_habit(habit, **updates) if updates else habit
        today = local_today(self.db, user_id)
        return self._enrich_habit(updated, today)

    def delete_habit(self, user_id: UUID, habit_id: UUID) -> None:
        habit = self.get_habit_or_404(user_id, habit_id)
        self.repo.delete_habit(habit)

    def log_habit(
        self,
        user_id: UUID,
        habit_id: UUID,
        payload: HabitLogRequest,
    ) -> HabitRead:
        self.get_habit_or_404(user_id, habit_id)
        today = local_today(self.db, user_id)
        target_date = payload.log_date or today
        self.repo.upsert_habit_log(
            user_id,
            habit_id,
            target_date,
            payload.completed,
            payload.notes,
        )
        refreshed = self.get_habit_or_404(user_id, habit_id)
        return self._enrich_habit(refreshed, today)
