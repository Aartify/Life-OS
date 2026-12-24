from collections import defaultdict, deque
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.task import Task, TaskDependency
from app.repositories.life_repository import LifeRepository
from app.repositories.task_calendar_repository import TaskCalendarRepository
from app.schemas.task import TaskCompleteRequest, TaskCreate, TaskRead, TaskUpdate


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _to_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


class TaskService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = TaskCalendarRepository(db)
        self.life_repo = LifeRepository(db)

    def _enrich_tasks(self, user_id: UUID, tasks: list[Task]) -> list[TaskRead]:
        all_tasks = self.repo.list_tasks(user_id)
        status_by_id = {t.id: t.status for t in all_tasks}
        deps = self.repo.list_dependencies(user_id)
        deps_by_task: dict[UUID, list[UUID]] = defaultdict(list)
        for dep in deps:
            deps_by_task[dep.task_id].append(dep.depends_on_task_id)

        result: list[TaskRead] = []
        for task in tasks:
            dep_ids = deps_by_task.get(task.id, [])
            blocked = sum(1 for dep_id in dep_ids if status_by_id.get(dep_id) != "completed")
            item = TaskRead.model_validate(task)
            item.dependency_ids = dep_ids
            item.blocked_by_count = blocked
            result.append(item)
        return result

    def _validate_links(
        self,
        user_id: UUID,
        *,
        life_area_id: UUID | None,
        project_id: UUID | None,
        milestone_id: UUID | None,
    ) -> tuple[UUID | None, UUID | None]:
        resolved_area = life_area_id
        resolved_project = project_id

        if life_area_id is not None and self.life_repo.get_life_area(user_id, life_area_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Life area not found.")

        if project_id is not None:
            project = self.life_repo.get_project(user_id, project_id)
            if project is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Project not found.",
                )
            if resolved_area is None:
                resolved_area = project.life_area_id

        if milestone_id is not None:
            milestone = self.life_repo.get_milestone_by_id(user_id, milestone_id)
            if milestone is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Milestone not found.",
                )
            if resolved_project is not None and milestone.project_id != resolved_project:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Milestone does not belong to the selected project.",
                )
            resolved_project = milestone.project_id

        return resolved_area, resolved_project

    def _creates_cycle(
        self,
        user_id: UUID,
        task_id: UUID,
        depends_on_task_id: UUID,
    ) -> bool:
        """Return True if adding task_id -> depends_on_task_id creates a dependency cycle."""
        if task_id == depends_on_task_id:
            return True

        deps = self.repo.list_dependencies(user_id)
        adj: dict[UUID, list[UUID]] = defaultdict(list)
        for dep in deps:
            adj[dep.task_id].append(dep.depends_on_task_id)

        # Check if depends_on_task_id already reaches task_id
        visited: set[UUID] = set()
        queue: deque[UUID] = deque([depends_on_task_id])
        while queue:
            current = queue.popleft()
            if current == task_id:
                return True
            if current in visited:
                continue
            visited.add(current)
            for nxt in adj.get(current, []):
                if nxt not in visited:
                    queue.append(nxt)
        return False

    def list_tasks(
        self,
        user_id: UUID,
        *,
        status_filter: str | None = None,
        priority: str | None = None,
        project_id: UUID | None = None,
        life_area_id: UUID | None = None,
    ) -> list[TaskRead]:
        tasks = self.repo.list_tasks(
            user_id,
            status=status_filter,
            priority=priority,
            project_id=project_id,
            life_area_id=life_area_id,
        )
        return self._enrich_tasks(user_id, tasks)

    def get_task_or_404(self, user_id: UUID, task_id: UUID) -> Task:
        task = self.repo.get_task(user_id, task_id)
        if task is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
        return task

    def get_task_read(self, user_id: UUID, task_id: UUID) -> TaskRead:
        task = self.get_task_or_404(user_id, task_id)
        return self._enrich_tasks(user_id, [task])[0]

    def create_task(self, user_id: UUID, payload: TaskCreate) -> TaskRead:
        resolved_area, resolved_project = self._validate_links(
            user_id,
            life_area_id=payload.life_area_id,
            project_id=payload.project_id,
            milestone_id=payload.milestone_id,
        )

        for dep_id in payload.dependency_ids:
            if self.repo.get_task(user_id, dep_id) is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Referenced dependency task not found.",
                )

        data = payload.model_dump(exclude={"dependency_ids"})
        data["life_area_id"] = resolved_area
        data["project_id"] = resolved_project
        data["scheduled_start"] = _to_utc(payload.scheduled_start)
        data["scheduled_end"] = _to_utc(payload.scheduled_end)
        if payload.status == "completed":
            data["completed_at"] = _utc_now()

        task = self.repo.create_task(user_id, **data)

        for dep_id in dict.fromkeys(payload.dependency_ids):
            if dep_id == task.id:
                continue
            self.repo.add_dependency(user_id, task.id, dep_id)

        return self.get_task_read(user_id, task.id)

    def update_task(self, user_id: UUID, task_id: UUID, payload: TaskUpdate) -> TaskRead:
        task = self.get_task_or_404(user_id, task_id)
        updates = payload.model_dump(exclude_unset=True)

        if any(k in updates for k in ("life_area_id", "project_id", "milestone_id")):
            resolved_area, resolved_project = self._validate_links(
                user_id,
                life_area_id=updates.get("life_area_id", task.life_area_id),
                project_id=updates.get("project_id", task.project_id),
                milestone_id=updates.get("milestone_id", task.milestone_id),
            )
            updates["life_area_id"] = resolved_area
            updates["project_id"] = resolved_project

        if "scheduled_start" in updates:
            updates["scheduled_start"] = _to_utc(updates["scheduled_start"])
        if "scheduled_end" in updates:
            updates["scheduled_end"] = _to_utc(updates["scheduled_end"])

        eff_start = updates.get("scheduled_start", task.scheduled_start)
        eff_end = updates.get("scheduled_end", task.scheduled_end)
        if eff_start is not None and eff_end is not None and _to_utc(eff_end) <= _to_utc(eff_start):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="scheduled_end must be after scheduled_start.",
            )

        if updates.get("status") == "deferred" and task.status != "deferred":
            updates["postpone_count"] = task.postpone_count + 1
        elif (
            "due_date" in updates
            and task.due_date is not None
            and updates["due_date"] is not None
            and updates["due_date"] > task.due_date
        ):
            updates["postpone_count"] = task.postpone_count + 1

        if updates.get("status") == "completed" and task.completed_at is None:
            updates["completed_at"] = _utc_now()
        elif "status" in updates and updates["status"] != "completed":
            updates["completed_at"] = None

        updated = self.repo.update_task(task, **updates) if updates else task
        return self._enrich_tasks(user_id, [updated])[0]

    def complete_task(
        self,
        user_id: UUID,
        task_id: UUID,
        payload: TaskCompleteRequest | None = None,
    ) -> TaskRead:
        task = self.get_task_or_404(user_id, task_id)
        updates: dict[str, object] = {
            "status": "completed",
            "completed_at": _utc_now(),
        }
        if payload and payload.actual_duration_minutes is not None:
            updates["actual_duration_minutes"] = payload.actual_duration_minutes
        updated = self.repo.update_task(task, **updates)
        return self._enrich_tasks(user_id, [updated])[0]

    def delete_task(self, user_id: UUID, task_id: UUID) -> None:
        task = self.get_task_or_404(user_id, task_id)
        self.repo.delete_task(task)

    def add_dependency(
        self,
        user_id: UUID,
        task_id: UUID,
        depends_on_task_id: UUID,
    ) -> TaskDependency:
        self.get_task_or_404(user_id, task_id)
        self.get_task_or_404(user_id, depends_on_task_id)

        if task_id == depends_on_task_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="A task cannot depend on itself.",
            )

        existing = self.repo.get_dependency(user_id, task_id, depends_on_task_id)
        if existing is not None:
            return existing

        if self._creates_cycle(user_id, task_id, depends_on_task_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Circular task dependency is not allowed.",
            )

        return self.repo.add_dependency(user_id, task_id, depends_on_task_id)

    def remove_dependency(
        self,
        user_id: UUID,
        task_id: UUID,
        depends_on_task_id: UUID,
    ) -> None:
        dep = self.repo.get_dependency(user_id, task_id, depends_on_task_id)
        if dep is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task dependency not found.",
            )
        self.repo.remove_dependency(dep)
