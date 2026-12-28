from collections import defaultdict
from datetime import datetime, time, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.adaptive_engine.proposal_manager import ProposalManager
from app.repositories.life_repository import LifeRepository
from app.repositories.task_calendar_repository import TaskCalendarRepository
from app.repositories.user_repository import UserRepository
from app.schemas.memory_insights import (
    DeadlineItem,
    HabitConsistencyItem,
    InsightsOverviewResponse,
    PlannedVsActualSummary,
    PostponedTaskItem,
    TimeCalibrationItem,
    WeeklyCompletedItem,
    WeeklyConflictItem,
    WeeklyReviewResponse,
    WorkloadByAreaItem,
)
from app.services.calendar_service import CalendarService, to_utc
from app.services.habit_service import HabitService
from app.services.life_service import LifeService


class InsightsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.life_repo = LifeRepository(db)
        self.task_repo = TaskCalendarRepository(db)
        self.life_service = LifeService(db)
        self.habit_service = HabitService(db)
        self.calendar_service = CalendarService(db)
        self.proposal_manager = ProposalManager(db)

    def _user_zone(self, user_id: UUID) -> ZoneInfo:
        prefs = self.user_repo.get_preferences(user_id)
        tz = prefs.timezone if prefs and prefs.timezone else "UTC"
        try:
            return ZoneInfo(tz)
        except Exception:
            return ZoneInfo("UTC")

    def get_overview(self, user_id: UUID) -> InsightsOverviewResponse:
        zone = self._user_zone(user_id)
        now_utc = datetime.now(timezone.utc)
        today = now_utc.astimezone(zone).date()
        week_start = today - timedelta(days=6)
        month_start = today - timedelta(days=29)

        tasks = self.task_repo.list_tasks(user_id)
        areas = self.life_repo.list_life_areas(user_id)
        goals = [g for g in self.life_service.list_goals(user_id) if g.status != "archived"]
        projects = [p for p in self.life_service.list_projects(user_id) if p.status != "archived"]
        habits = self.task_repo.list_habits(user_id)
        habit_reads = {h.id: h for h in self.habit_service.list_habits(user_id)}

        completed_tasks = [t for t in tasks if t.status == "completed" and t.completed_at]
        open_tasks = [t for t in tasks if t.status not in ("completed", "cancelled")]

        completed_today = 0
        completed_week = 0
        completed_month = 0
        for t in completed_tasks:
            assert t.completed_at is not None
            c_date = to_utc(t.completed_at).astimezone(zone).date()
            if c_date == today:
                completed_today += 1
            if c_date >= week_start:
                completed_week += 1
            if c_date >= month_start:
                completed_month += 1

        overdue_count = sum(1 for t in open_tasks if t.due_date and t.due_date < today)

        # Planned vs Actual duration calibration
        compared: list[TimeCalibrationItem] = []
        tot_est = 0
        tot_act = 0
        for t in completed_tasks:
            if t.estimated_duration_minutes and t.actual_duration_minutes:
                tot_est += t.estimated_duration_minutes
                tot_act += t.actual_duration_minutes
                compared.append(
                    TimeCalibrationItem(
                        task_id=t.id,
                        title=t.title,
                        estimated_minutes=t.estimated_duration_minutes,
                        actual_minutes=t.actual_duration_minutes,
                        variance_minutes=t.actual_duration_minutes - t.estimated_duration_minutes,
                    )
                )

        accuracy: int | None = None
        if tot_est > 0 and tot_act > 0:
            ratio = min(tot_est, tot_act) / max(tot_est, tot_act)
            accuracy = round(ratio * 100)

        planned_vs_actual = PlannedVsActualSummary(
            compared_task_count=len(compared),
            total_estimated_minutes=tot_est,
            total_actual_minutes=tot_act,
            accuracy_percent=accuracy,
            recent_comparisons=compared[:6],
        )

        # Habit consistency (7d & 30d)
        habit_items: list[HabitConsistencyItem] = []
        for h in habits:
            completed_dates = {log.log_date for log in (h.logs or []) if log.completed}
            c7 = sum(1 for d in completed_dates if week_start <= d <= today)
            c30 = sum(1 for d in completed_dates if month_start <= d <= today)
            streak = habit_reads[h.id].streak_days if h.id in habit_reads else 0
            habit_items.append(
                HabitConsistencyItem(
                    habit_id=h.id,
                    name=h.name,
                    streak_days=streak,
                    completions_7d=c7,
                    completions_30d=c30,
                    consistency_percent_30d=round((c30 / 30) * 100),
                )
            )

        # Workload distribution by Life Area
        area_map = {a.id: a for a in areas}
        open_by_area: dict[UUID | None, int] = defaultdict(int)
        est_min_by_area: dict[UUID | None, int] = defaultdict(int)
        comp_30_by_area: dict[UUID | None, int] = defaultdict(int)

        for t in open_tasks:
            open_by_area[t.life_area_id] += 1
            est_min_by_area[t.life_area_id] += t.estimated_duration_minutes or 0
        for t in completed_tasks:
            if t.completed_at and to_utc(t.completed_at).astimezone(zone).date() >= month_start:
                comp_30_by_area[t.life_area_id] += 1

        all_area_keys = set(open_by_area) | set(comp_30_by_area) | set(area_map)
        workload: list[WorkloadByAreaItem] = []
        for aid in all_area_keys:
            if aid is None and open_by_area[None] == 0 and comp_30_by_area[None] == 0:
                continue
            area_obj = area_map.get(aid) if aid else None
            workload.append(
                WorkloadByAreaItem(
                    life_area_id=aid,
                    name=area_obj.name if area_obj else "Unassigned",
                    color=area_obj.color if area_obj else "#7B7469",
                    open_tasks=open_by_area[aid],
                    completed_tasks_30d=comp_30_by_area[aid],
                    estimated_open_minutes=est_min_by_area[aid],
                )
            )
        workload.sort(key=lambda w: (-w.open_tasks, -w.completed_tasks_30d, w.name))

        # Frequently postponed tasks
        postponed = [
            PostponedTaskItem(
                task_id=t.id,
                title=t.title,
                priority=t.priority,
                postpone_count=t.postpone_count,
                due_date=t.due_date,
            )
            for t in open_tasks
            if (t.postpone_count or 0) > 0
        ]
        postponed.sort(key=lambda item: (-item.postpone_count, item.title))

        # Upcoming & overdue deadlines (tasks, projects, important dates)
        deadlines: list[DeadlineItem] = []
        horizon = today + timedelta(days=14)
        for t in open_tasks:
            if t.due_date and t.due_date <= horizon:
                diff = (t.due_date - today).days
                deadlines.append(
                    DeadlineItem(
                        kind="task",
                        item_id=t.id,
                        title=t.title,
                        due_date=t.due_date,
                        days_remaining=diff,
                        is_overdue=diff < 0,
                    )
                )
        for p in projects:
            if p.status != "completed" and p.deadline and p.deadline <= horizon:
                diff = (p.deadline - today).days
                deadlines.append(
                    DeadlineItem(
                        kind="project",
                        item_id=p.id,
                        title=p.name,
                        due_date=p.deadline,
                        days_remaining=diff,
                        is_overdue=diff < 0,
                    )
                )
        for area in areas:
            for note in self.life_repo.list_notes(user_id, area.id):
                if note.is_important_date and note.note_date and today <= note.note_date <= horizon:
                    diff = (note.note_date - today).days
                    deadlines.append(
                        DeadlineItem(
                            kind="important_date",
                            item_id=note.id,
                            title=f"{note.title} ({area.name})",
                            due_date=note.note_date,
                            days_remaining=diff,
                            is_overdue=False,
                        )
                    )
        deadlines.sort(key=lambda d: (d.due_date, d.title))

        return InsightsOverviewResponse(
            as_of_date=today,
            completed_today=completed_today,
            completed_this_week=completed_week,
            completed_this_month=completed_month,
            open_tasks_count=len(open_tasks),
            overdue_tasks_count=overdue_count,
            planned_vs_actual=planned_vs_actual,
            goals=goals,
            projects=projects,
            habit_consistency=habit_items,
            workload_by_area=workload,
            frequently_postponed=postponed[:10],
            upcoming_deadlines=deadlines[:15],
        )

    def get_weekly_review(self, user_id: UUID) -> WeeklyReviewResponse:
        zone = self._user_zone(user_id)
        now_utc = datetime.now(timezone.utc)
        today = now_utc.astimezone(zone).date()
        week_start = today - timedelta(days=6)
        week_start_utc = datetime.combine(week_start, time.min, tzinfo=zone).astimezone(
            timezone.utc
        )

        overview = self.get_overview(user_id)
        tasks = self.task_repo.list_tasks(user_id)
        projects_orm = self.life_repo.list_projects(user_id)

        # 1. What was completed?
        completed_items: list[WeeklyCompletedItem] = []
        for t in tasks:
            if t.status == "completed" and t.completed_at:
                c_utc = to_utc(t.completed_at)
                if c_utc >= week_start_utc:
                    completed_items.append(
                        WeeklyCompletedItem(
                            kind="task",
                            title=t.title,
                            completed_at=c_utc,
                        )
                    )
        for p in projects_orm:
            for m in p.milestones or []:
                if m.is_completed and m.completed_at:
                    c_utc = to_utc(m.completed_at)
                    if c_utc >= week_start_utc:
                        completed_items.append(
                            WeeklyCompletedItem(
                                kind="milestone",
                                title=f"{m.title} ({p.name})",
                                completed_at=c_utc,
                            )
                        )
        completed_items.sort(key=lambda i: i.completed_at, reverse=True)

        # 2. What remains unfinished?
        open_tasks = [t for t in tasks if t.status not in ("completed", "cancelled")]
        unfinished = [
            PostponedTaskItem(
                task_id=t.id,
                title=t.title,
                priority=t.priority,
                postpone_count=t.postpone_count,
                due_date=t.due_date,
            )
            for t in open_tasks
            if (t.due_date is not None and t.due_date <= today + timedelta(days=2))
            or t.status == "deferred"
            or t.postpone_count > 0
        ]

        # 3. Which goals progressed?
        progressed_goals = [
            g for g in overview.goals if g.progress_percent > 0 or g.completed_task_count > 0
        ]

        # 4. Approaching deadlines
        approaching = overview.upcoming_deadlines

        # 5. Scheduling conflicts & adaptation events in past 7 days
        conflicts: list[WeeklyConflictItem] = []
        cal_events = self.calendar_service.list_events(
            user_id,
            range_start=week_start_utc,
            range_end=now_utc + timedelta(days=2),
        )
        seen_conflict_keys: set[str] = set()
        for ev in cal_events:
            for c in ev.conflicts:
                key = f"{ev.source_event_id}:{c.kind}:{c.message}"
                if key in seen_conflict_keys:
                    continue
                seen_conflict_keys.add(key)
                conflicts.append(
                    WeeklyConflictItem(
                        kind="calendar_overlap",
                        title=ev.title,
                        detail=c.message,
                        occurred_at=ev.start_time,
                    )
                )

        for ev in self.proposal_manager.list_events(user_id):
            if to_utc(ev.created_at) >= week_start_utc:
                conflicts.append(
                    WeeklyConflictItem(
                        kind="adaptation_event",
                        title=ev.title,
                        detail=str(ev.impact_summary.get("summary") or ev.description or ""),
                        occurred_at=to_utc(ev.created_at),
                    )
                )

        for prop in self.proposal_manager.list_proposals(user_id, status_filter="rejected"):
            if to_utc(prop.created_at) >= week_start_utc:
                conflicts.append(
                    WeeklyConflictItem(
                        kind="rejected_proposal",
                        title=prop.summary,
                        detail=prop.rejection_reason or "Rejected by user",
                        occurred_at=to_utc(prop.created_at),
                    )
                )
        conflicts.sort(key=lambda c: c.occurred_at, reverse=True)

        # 6. Actionable recommendations for next week
        recs: list[str] = []
        if overview.overdue_tasks_count > 0:
            recs.append(
                f"You have {overview.overdue_tasks_count} overdue task(s). Run the Adaptive Planner to reschedule or defer them realistically."
            )
        if overview.frequently_postponed:
            top_postponed = overview.frequently_postponed[0]
            recs.append(
                f"'{top_postponed.title}' has been postponed {top_postponed.postpone_count} time(s)—consider breaking it into a smaller 25-minute first step."
            )
        pva = overview.planned_vs_actual
        if pva.compared_task_count >= 2 and pva.total_estimated_minutes > 0:
            ratio = pva.total_actual_minutes / pva.total_estimated_minutes
            if ratio > 1.25:
                pct_over = round((ratio - 1) * 100)
                recs.append(
                    f"Tasks took ~{pct_over}% longer than estimated on average. Pad future duration estimates to reduce schedule spillover."
                )
        low_habits = [h for h in overview.habit_consistency if h.completions_7d <= 2]
        if low_habits:
            recs.append(
                f"Habit '{low_habits[0].name}' had {low_habits[0].completions_7d}/7 completions this week—try anchoring it to a fixed time window."
            )
        if len(conflicts) >= 2:
            recs.append(
                f"{len(conflicts)} scheduling conflict/adaptation events occurred this week; review your unavailable windows in Settings."
            )
        if not recs:
            recs.append(
                "Steady week with no major bottlenecks detected—protect your daily focus blocks and review upcoming deadlines early."
            )

        return WeeklyReviewResponse(
            week_start=week_start,
            week_end=today,
            completed_items=completed_items[:20],
            unfinished_items=unfinished[:12],
            progressed_goals=progressed_goals,
            approaching_deadlines=approaching,
            scheduling_conflicts=conflicts[:15],
            next_week_recommendations=recs,
        )
