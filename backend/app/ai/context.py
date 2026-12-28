import json
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.adaptive_engine.proposal_manager import ProposalManager
from app.models.user import User
from app.repositories.life_repository import LifeRepository
from app.repositories.task_calendar_repository import TaskCalendarRepository
from app.repositories.user_repository import UserRepository
from app.services.calendar_service import CalendarService
from app.services.memory_service import MemoryService


class ContextRetriever:
    """Collect minimal, user-scoped LifeOS context for the AI Copilot."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.life_repo = LifeRepository(db)
        self.task_repo = TaskCalendarRepository(db)
        self.calendar_service = CalendarService(db)
        self.proposal_manager = ProposalManager(db)
        self.memory_service = MemoryService(db)

    def build_context_snapshot(self, user: User) -> dict[str, object]:
        prefs = self.user_repo.get_preferences(user.id)
        areas = self.life_repo.list_life_areas(user.id)
        goals = self.life_repo.list_goals(user.id)
        projects = self.life_repo.list_projects(user.id)
        tasks = self.task_repo.list_tasks(user.id)
        habits = self.task_repo.list_habits(user.id)
        pending_proposals = self.proposal_manager.list_proposals(user.id, status_filter="pending")
        memories = self.memory_service.list_memories(user.id, active_only=True)

        now = datetime.now(timezone.utc)
        events = self.calendar_service.list_events(
            user.id,
            range_start=now - timedelta(hours=12),
            range_end=now + timedelta(days=7),
        )

        open_tasks = [t for t in tasks if t.status not in ("completed", "cancelled")]
        completed_recent = [t for t in tasks if t.status == "completed"][:10]

        return {
            "current_utc_time": now.isoformat(),
            "user_name": user.full_name,
            "preferences": {
                "timezone": prefs.timezone if prefs else "UTC",
                "work_start_time": prefs.work_start_time if prefs else "09:00",
                "work_end_time": prefs.work_end_time if prefs else "17:00",
                "daily_focus_minutes": prefs.daily_focus_minutes if prefs else 240,
                "protected_rest_start": prefs.protected_rest_start if prefs else None,
                "protected_rest_end": prefs.protected_rest_end if prefs else None,
                "planning_style": prefs.planning_style if prefs else "balanced",
            },
            "life_areas": [a.name for a in areas],
            "goals": [
                {
                    "title": g.title,
                    "status": g.status,
                    "priority": g.priority,
                    "target_date": g.target_date.isoformat() if g.target_date else None,
                }
                for g in goals[:12]
            ],
            "projects": [
                {
                    "name": p.name,
                    "status": p.status,
                    "deadline": p.deadline.isoformat() if p.deadline else None,
                }
                for p in projects[:15]
            ],
            "open_tasks": [
                {
                    "id": str(t.id),
                    "title": t.title,
                    "priority": t.priority,
                    "status": t.status,
                    "due_date": t.due_date.isoformat() if t.due_date else None,
                    "estimated_duration_minutes": t.estimated_duration_minutes,
                    "postpone_count": t.postpone_count,
                }
                for t in open_tasks[:25]
            ],
            "recently_completed_tasks": [t.title for t in completed_recent],
            "upcoming_calendar_events": [
                {
                    "id": str(ev.source_event_id or ev.id),
                    "title": ev.title,
                    "start_time": ev.start_time.isoformat(),
                    "end_time": ev.end_time.isoformat(),
                    "commitment_type": ev.commitment_type,
                }
                for ev in events[:25]
            ],
            "active_habits": [h.name for h in habits],
            "pending_schedule_proposals": len(pending_proposals),
            "structured_memories": [
                {
                    "category": m.category,
                    "key": m.key,
                    "content": m.content,
                }
                for m in memories[:20]
            ],
        }

    def format_context_json(self, user: User) -> str:
        return json.dumps(self.build_context_snapshot(user), indent=2)
