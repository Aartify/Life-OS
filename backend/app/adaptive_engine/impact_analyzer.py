from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import timedelta
from uuid import UUID

from app.adaptive_engine.event_detector import DetectedEvent
from app.models.life import Goal, Project
from app.models.task import CalendarEvent, Task, TaskDependency
from app.services.calendar_service import to_utc


@dataclass
class ImpactReport:
    affected_task_ids: list[UUID] = field(default_factory=list)
    displaced_flexible_event_ids: list[UUID] = field(default_factory=list)
    fixed_event_conflicts: list[str] = field(default_factory=list)
    affected_project_ids: list[UUID] = field(default_factory=list)
    affected_goal_ids: list[UUID] = field(default_factory=list)
    deadline_risks: list[str] = field(default_factory=list)
    summary: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "affected_task_ids": [str(x) for x in self.affected_task_ids],
            "displaced_flexible_event_ids": [str(x) for x in self.displaced_flexible_event_ids],
            "fixed_event_conflicts": self.fixed_event_conflicts,
            "affected_project_ids": [str(x) for x in self.affected_project_ids],
            "affected_goal_ids": [str(x) for x in self.affected_goal_ids],
            "deadline_risks": self.deadline_risks,
            "summary": self.summary,
        }


class ImpactAnalyzer:
    """Walk tasks, dependencies, projects, goals, and calendar blocks to gauge consequences."""

    def analyze(
        self,
        detected: DetectedEvent,
        *,
        tasks: list[Task],
        dependencies: list[TaskDependency],
        events: list[CalendarEvent],
        projects: list[Project],
        goals: list[Goal],
    ) -> ImpactReport:
        report = ImpactReport()
        open_tasks = [t for t in tasks if t.status not in ("completed", "cancelled")]
        task_by_id = {t.id: t for t in tasks}
        project_by_id = {p.id: p for p in projects}
        goal_by_id = {g.id: g for g in goals}

        # Reverse adjacency: prereq -> tasks that depend on it
        dependents_map: dict[UUID, list[UUID]] = defaultdict(list)
        for dep in dependencies:
            dependents_map[dep.depends_on_task_id].append(dep.task_id)

        affected_tasks: set[UUID] = set()

        # 1. Check calendar overlap displacement for time-window triggers
        if detected.window_start and detected.window_end and detected.event_type in (
            "user_unavailable",
            "new_commitment",
        ):
            for ev in events:
                if ev.id == detected.target_event_id:
                    continue
                ev_start = to_utc(ev.start_time)
                ev_end = to_utc(ev.end_time)
                if ev_start < detected.window_end and ev_end > detected.window_start:
                    if ev.commitment_type == "fixed":
                        report.fixed_event_conflicts.append(
                            f"Fixed commitment '{ev.title}' overlaps this window and will stay locked."
                        )
                    else:
                        report.displaced_flexible_event_ids.append(ev.id)
                        if ev.task_id:
                            affected_tasks.add(ev.task_id)

        # 2. Target task & downstream dependency traversal
        if detected.target_task_id and detected.target_task_id in task_by_id:
            affected_tasks.add(detected.target_task_id)

        if detected.target_project_id:
            for t in open_tasks:
                if t.project_id == detected.target_project_id:
                    affected_tasks.add(t.id)

        # For manual_replan or meeting_cancelled, include open unscheduled/overdue/upcoming tasks
        if detected.event_type in ("manual_replan", "meeting_cancelled", "missed_task"):
            for t in open_tasks:
                if t.scheduled_start is None or t.status in ("deferred", "not_started", "in_progress"):
                    affected_tasks.add(t.id)

        # Traverse downstream dependencies
        queue: deque[UUID] = deque(affected_tasks)
        while queue:
            cur = queue.popleft()
            for child_id in dependents_map.get(cur, []):
                if child_id in task_by_id and task_by_id[child_id].status not in (
                    "completed",
                    "cancelled",
                ):
                    if child_id not in affected_tasks:
                        affected_tasks.add(child_id)
                        queue.append(child_id)

        report.affected_task_ids = list(affected_tasks)

        # 3. Collect linked projects, goals, and deadline risks
        project_ids: set[UUID] = set()
        goal_ids: set[UUID] = set()
        ref_date = detected.reference_time.date()

        for tid in affected_tasks:
            t = task_by_id.get(tid)
            if not t:
                continue
            if t.due_date is not None:
                if t.due_date < ref_date:
                    report.deadline_risks.append(f"'{t.title}' is already past due ({t.due_date}).")
                elif t.due_date <= ref_date + timedelta(days=2):
                    report.deadline_risks.append(
                        f"'{t.title}' is due soon ({t.due_date})."
                    )
            if t.project_id and t.project_id in project_by_id:
                project_ids.add(t.project_id)
                proj = project_by_id[t.project_id]
                if proj.goal_id and proj.goal_id in goal_by_id:
                    goal_ids.add(proj.goal_id)

        report.affected_project_ids = list(project_ids)
        report.affected_goal_ids = list(goal_ids)

        parts = [
            f"{len(report.displaced_flexible_event_ids)} flexible block(s) affected",
            f"{len(report.affected_task_ids)} open task(s) evaluated",
        ]
        if report.deadline_risks:
            parts.append(f"{len(report.deadline_risks)} deadline risk(s) flagged")
        if report.fixed_event_conflicts:
            parts.append(f"{len(report.fixed_event_conflicts)} fixed commitment(s) locked")
        report.summary = "; ".join(parts) + "."
        return report
