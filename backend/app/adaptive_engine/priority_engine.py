from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from app.models.life import Goal, Project
from app.models.task import Task, TaskDependency

_TASK_PRIORITY_WEIGHT = {
    "urgent": 42.0,
    "high": 30.0,
    "medium": 18.0,
    "low": 8.0,
}

_GOAL_PRIORITY_WEIGHT = {
    "critical": 18.0,
    "high": 12.0,
    "medium": 6.0,
    "low": 2.0,
}


@dataclass
class TaskPriorityScore:
    task_id: UUID
    total_score: float
    urgency_score: float
    importance_score: float
    goal_score: float
    dependency_score: float
    postpone_boost: float


class PriorityEngine:
    """Compute transparent, deterministic priority scores for tasks."""

    def rank_tasks(
        self,
        tasks: list[Task],
        *,
        dependencies: list[TaskDependency],
        projects: list[Project],
        goals: list[Goal],
        reference_date: date,
    ) -> dict[UUID, TaskPriorityScore]:
        project_by_id = {p.id: p for p in projects}
        goal_by_id = {g.id: g for g in goals}

        downstream_counts: dict[UUID, int] = defaultdict(int)
        for dep in dependencies:
            downstream_counts[dep.depends_on_task_id] += 1

        scores: dict[UUID, TaskPriorityScore] = {}
        for task in tasks:
            importance = _TASK_PRIORITY_WEIGHT.get(task.priority, 15.0)

            urgency = 5.0
            if task.due_date is not None:
                days_left = (task.due_date - reference_date).days
                if days_left < 0:
                    urgency = 45.0
                elif days_left == 0:
                    urgency = 38.0
                elif days_left == 1:
                    urgency = 30.0
                elif days_left <= 3:
                    urgency = 22.0
                elif days_left <= 7:
                    urgency = 14.0
                else:
                    urgency = 7.0

            goal_boost = 0.0
            if task.project_id and task.project_id in project_by_id:
                proj = project_by_id[task.project_id]
                if proj.goal_id and proj.goal_id in goal_by_id:
                    goal = goal_by_id[proj.goal_id]
                    if goal.status == "active":
                        goal_boost = _GOAL_PRIORITY_WEIGHT.get(goal.priority, 6.0)

            dep_boost = min(downstream_counts.get(task.id, 0) * 8.0, 24.0)
            postpone_boost = min((task.postpone_count or 0) * 5.0, 20.0)

            total = round(
                importance + urgency + goal_boost + dep_boost + postpone_boost,
                2,
            )
            scores[task.id] = TaskPriorityScore(
                task_id=task.id,
                total_score=total,
                urgency_score=urgency,
                importance_score=importance,
                goal_score=goal_boost,
                dependency_score=dep_boost,
                postpone_boost=postpone_boost,
            )
        return scores
