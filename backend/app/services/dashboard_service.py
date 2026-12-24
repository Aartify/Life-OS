from datetime import datetime, time, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.repositories.user_repository import UserRepository
from app.schemas.task import DailyProgressStats, DashboardSummaryResponse, TaskRead
from app.services.calendar_service import CalendarService, to_utc
from app.services.habit_service import HabitService, local_today
from app.services.life_service import LifeService
from app.services.task_service import TaskService

_PRIORITY_RANK = {"urgent": 0, "high": 1, "medium": 2, "low": 3}


def _priority_sort_key(task: TaskRead) -> tuple[int, int, str]:
    rank = _PRIORITY_RANK.get(task.priority, 9)
    has_due = 0 if task.due_date is not None else 1
    due_str = task.due_date.isoformat() if task.due_date is not None else "9999-12-31"
    return (rank, has_due, due_str)


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.life_service = LifeService(db)
        self.task_service = TaskService(db)
        self.calendar_service = CalendarService(db)
        self.habit_service = HabitService(db)
        self.user_repo = UserRepository(db)

    def get_summary(self, user_id: UUID) -> DashboardSummaryResponse:
        prefs = self.user_repo.get_preferences(user_id)
        tz_name = prefs.timezone if prefs and prefs.timezone else "UTC"
        try:
            zone = ZoneInfo(tz_name)
        except Exception:
            zone = ZoneInfo("UTC")

        today = local_today(self.db, user_id)
        today_start = datetime.combine(today, time.min, tzinfo=zone).astimezone(timezone.utc)
        today_end = datetime.combine(today + timedelta(days=1), time.min, tzinfo=zone).astimezone(
            timezone.utc
        )
        upcoming_end = datetime.combine(
            today + timedelta(days=7), time.min, tzinfo=zone
        ).astimezone(timezone.utc)

        today_schedule = self.calendar_service.list_events(
            user_id,
            range_start=today_start,
            range_end=today_end,
        )
        upcoming_raw = self.calendar_service.list_events(
            user_id,
            range_start=today_end,
            range_end=upcoming_end,
        )
        upcoming_events = upcoming_raw[:8]

        all_tasks = self.task_service.list_tasks(user_id)
        open_tasks = [
            t for t in all_tasks if t.status not in ("completed", "cancelled")
        ]
        overdue_tasks = [
            t for t in open_tasks if t.due_date is not None and t.due_date < today
        ]
        overdue_tasks.sort(key=_priority_sort_key)

        pending_tasks = sorted(open_tasks, key=_priority_sort_key)
        top_priorities = pending_tasks[:3]

        tasks_completed_today = sum(
            1
            for t in all_tasks
            if t.status == "completed"
            and t.completed_at is not None
            and to_utc(t.completed_at).astimezone(zone).date() == today
        )
        tasks_due_today = sum(
            1 for t in all_tasks if t.due_date == today and t.status != "cancelled"
        )
        scheduled_minutes_today = sum(
            int((ev.end_time - ev.start_time).total_seconds() // 60)
            for ev in today_schedule
            if ev.event_type not in ("rest", "unavailable")
        )

        goals = [g for g in self.life_service.list_goals(user_id) if g.status == "active"][:6]
        projects = [
            p for p in self.life_service.list_projects(user_id) if p.status != "archived"
        ][:6]
        habits = self.habit_service.list_habits(user_id)
        habits_completed_today = sum(1 for h in habits if h.completed_today)

        return DashboardSummaryResponse(
            today_date=today,
            today_schedule=today_schedule,
            upcoming_events=upcoming_events,
            top_priorities=top_priorities,
            overdue_tasks=overdue_tasks,
            pending_tasks=pending_tasks[:10],
            goals=goals,
            projects=projects,
            habits=habits,
            daily_progress=DailyProgressStats(
                tasks_completed_today=tasks_completed_today,
                tasks_due_today=tasks_due_today,
                overdue_count=len(overdue_tasks),
                pending_count=len(open_tasks),
                scheduled_minutes_today=scheduled_minutes_today,
                habits_completed_today=habits_completed_today,
                habits_total_active=len(habits),
            ),
        )
