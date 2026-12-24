from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.life import Goal, LifeArea, LifeAreaNote, Milestone, Project
from app.repositories.life_repository import LifeRepository
from app.repositories.task_calendar_repository import TaskCalendarRepository
from app.schemas.life import (
    GoalCreate,
    GoalRead,
    GoalUpdate,
    LifeAreaCreate,
    LifeAreaNoteCreate,
    LifeAreaNoteUpdate,
    LifeAreaRead,
    LifeAreaUpdate,
    MilestoneCreate,
    MilestoneUpdate,
    ProjectCreate,
    ProjectRead,
    ProjectUpdate,
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _pct(done: int, total: int) -> int:
    if total <= 0:
        return 0
    return round((done / total) * 100)


class LifeService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = LifeRepository(db)
        self.task_repo = TaskCalendarRepository(db)

    def ensure_default_life_areas(self, user_id: UUID) -> list[LifeArea]:
        return self.repo.seed_default_life_areas(user_id)

    def list_life_areas(self, user_id: UUID, include_archived: bool = False) -> list[LifeAreaRead]:
        # Lazily seed defaults for accounts created before Phase 2
        self.repo.seed_default_life_areas(user_id)
        areas = self.repo.list_life_areas(user_id, include_archived=include_archived)
        goals = self.repo.list_goals(user_id)
        projects = self.repo.list_projects(user_id)
        tasks = self.task_repo.list_tasks(user_id)
        habits = self.task_repo.list_habits(user_id)

        result: list[LifeAreaRead] = []
        for area in areas:
            area_goals = [g for g in goals if g.life_area_id == area.id and g.status != "archived"]
            area_projects = [
                p for p in projects if p.life_area_id == area.id and p.status != "archived"
            ]
            area_tasks = [t for t in tasks if t.life_area_id == area.id and t.status != "cancelled"]
            completed_tasks = sum(1 for t in area_tasks if t.status == "completed")
            open_tasks = sum(
                1 for t in area_tasks if t.status not in ("completed", "cancelled")
            )
            area_habits = [h for h in habits if h.life_area_id == area.id]

            item = LifeAreaRead.model_validate(area)
            item.goal_count = len(area_goals)
            item.project_count = len(area_projects)
            item.open_task_count = open_tasks
            item.habit_count = len(area_habits)
            item.progress_percent = _pct(completed_tasks, len(area_tasks))
            result.append(item)
        return result

    def get_life_area_or_404(self, user_id: UUID, area_id: UUID) -> LifeArea:
        area = self.repo.get_life_area(user_id, area_id)
        if area is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Life area not found.",
            )
        return area

    def create_life_area(self, user_id: UUID, payload: LifeAreaCreate) -> LifeAreaRead:
        area = self.repo.create_life_area(
            user_id,
            name=payload.name,
            description=payload.description,
            color=payload.color,
        )
        return LifeAreaRead.model_validate(area)

    def update_life_area(
        self,
        user_id: UUID,
        area_id: UUID,
        payload: LifeAreaUpdate,
    ) -> LifeAreaRead:
        area = self.get_life_area_or_404(user_id, area_id)
        updates = payload.model_dump(exclude_unset=True)
        updated = self.repo.update_life_area(area, **updates) if updates else area
        return LifeAreaRead.model_validate(updated)

    def delete_life_area(self, user_id: UUID, area_id: UUID) -> None:
        area = self.get_life_area_or_404(user_id, area_id)
        self.repo.delete_life_area(area)

    # Notes & important dates
    def list_notes(self, user_id: UUID, area_id: UUID) -> list[LifeAreaNote]:
        self.get_life_area_or_404(user_id, area_id)
        return self.repo.list_notes(user_id, area_id)

    def create_note(
        self,
        user_id: UUID,
        area_id: UUID,
        payload: LifeAreaNoteCreate,
    ) -> LifeAreaNote:
        self.get_life_area_or_404(user_id, area_id)
        return self.repo.create_note(user_id, area_id, **payload.model_dump())

    def update_note(
        self,
        user_id: UUID,
        area_id: UUID,
        note_id: UUID,
        payload: LifeAreaNoteUpdate,
    ) -> LifeAreaNote:
        note = self.repo.get_note(user_id, area_id, note_id)
        if note is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Life area note not found.",
            )
        updates = payload.model_dump(exclude_unset=True)
        return self.repo.update_note(note, **updates) if updates else note

    def delete_note(self, user_id: UUID, area_id: UUID, note_id: UUID) -> None:
        note = self.repo.get_note(user_id, area_id, note_id)
        if note is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Life area note not found.",
            )
        self.repo.delete_note(note)

    # Goals
    def _validate_life_area_ref(self, user_id: UUID, life_area_id: UUID | None) -> None:
        if life_area_id is not None:
            self.get_life_area_or_404(user_id, life_area_id)

    def _enrich_goal(self, goal: Goal, projects: list[Project], tasks: list) -> GoalRead:
        goal_projects = [p for p in projects if p.goal_id == goal.id]
        project_ids = {p.id for p in goal_projects}
        goal_tasks = [
            t for t in tasks if t.project_id in project_ids and t.status != "cancelled"
        ]
        completed_tasks = sum(1 for t in goal_tasks if t.status == "completed")

        if goal.status == "completed":
            progress = 100
        elif goal_tasks:
            progress = _pct(completed_tasks, len(goal_tasks))
        elif goal_projects:
            completed_projects = sum(1 for p in goal_projects if p.status == "completed")
            progress = _pct(completed_projects, len(goal_projects))
        else:
            progress = 0

        read = GoalRead.model_validate(goal)
        read.project_count = len(goal_projects)
        read.task_count = len(goal_tasks)
        read.completed_task_count = completed_tasks
        read.progress_percent = progress
        return read

    def list_goals(self, user_id: UUID, life_area_id: UUID | None = None) -> list[GoalRead]:
        goals = self.repo.list_goals(user_id, life_area_id=life_area_id)
        projects = self.repo.list_projects(user_id)
        tasks = self.task_repo.list_tasks(user_id)
        return [self._enrich_goal(g, projects, tasks) for g in goals]

    def get_goal_or_404(self, user_id: UUID, goal_id: UUID) -> Goal:
        goal = self.repo.get_goal(user_id, goal_id)
        if goal is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found.")
        return goal

    def create_goal(self, user_id: UUID, payload: GoalCreate) -> GoalRead:
        self._validate_life_area_ref(user_id, payload.life_area_id)
        data = payload.model_dump()
        if payload.status == "completed":
            data["completed_at"] = _utc_now()
        goal = self.repo.create_goal(user_id, **data)
        return self._enrich_goal(goal, [], [])

    def update_goal(self, user_id: UUID, goal_id: UUID, payload: GoalUpdate) -> GoalRead:
        goal = self.get_goal_or_404(user_id, goal_id)
        updates = payload.model_dump(exclude_unset=True)
        if "life_area_id" in updates:
            self._validate_life_area_ref(user_id, updates["life_area_id"])
        if updates.get("status") == "completed" and goal.completed_at is None:
            updates["completed_at"] = _utc_now()
        elif "status" in updates and updates["status"] != "completed":
            updates["completed_at"] = None
        updated = self.repo.update_goal(goal, **updates) if updates else goal
        projects = self.repo.list_projects(user_id)
        tasks = self.task_repo.list_tasks(user_id)
        return self._enrich_goal(updated, projects, tasks)

    def delete_goal(self, user_id: UUID, goal_id: UUID) -> None:
        goal = self.get_goal_or_404(user_id, goal_id)
        self.repo.delete_goal(goal)

    # Projects & Milestones
    def _enrich_project(self, project: Project, tasks: list) -> ProjectRead:
        project_tasks = [
            t for t in tasks if t.project_id == project.id and t.status != "cancelled"
        ]
        completed_tasks = sum(1 for t in project_tasks if t.status == "completed")
        milestones = project.milestones or []
        completed_milestones = sum(1 for m in milestones if m.is_completed)

        total_units = len(project_tasks) + len(milestones)
        done_units = completed_tasks + completed_milestones
        if project.status == "completed":
            progress = 100
        else:
            progress = _pct(done_units, total_units)

        read = ProjectRead.model_validate(project)
        read.task_count = len(project_tasks)
        read.completed_task_count = completed_tasks
        read.progress_percent = progress
        return read

    def list_projects(
        self,
        user_id: UUID,
        goal_id: UUID | None = None,
        life_area_id: UUID | None = None,
    ) -> list[ProjectRead]:
        projects = self.repo.list_projects(user_id, goal_id=goal_id, life_area_id=life_area_id)
        tasks = self.task_repo.list_tasks(user_id)
        return [self._enrich_project(p, tasks) for p in projects]

    def get_project_or_404(self, user_id: UUID, project_id: UUID) -> Project:
        project = self.repo.get_project(user_id, project_id)
        if project is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Project not found.",
            )
        return project

    def create_project(self, user_id: UUID, payload: ProjectCreate) -> ProjectRead:
        self._validate_life_area_ref(user_id, payload.life_area_id)
        life_area_id = payload.life_area_id
        if payload.goal_id is not None:
            goal = self.get_goal_or_404(user_id, payload.goal_id)
            if life_area_id is None:
                life_area_id = goal.life_area_id

        data = payload.model_dump()
        data["life_area_id"] = life_area_id
        project = self.repo.create_project(user_id, **data)
        return self._enrich_project(project, [])

    def update_project(
        self,
        user_id: UUID,
        project_id: UUID,
        payload: ProjectUpdate,
    ) -> ProjectRead:
        project = self.get_project_or_404(user_id, project_id)
        updates = payload.model_dump(exclude_unset=True)
        if "life_area_id" in updates:
            self._validate_life_area_ref(user_id, updates["life_area_id"])
        if "goal_id" in updates and updates["goal_id"] is not None:
            self.get_goal_or_404(user_id, updates["goal_id"])
        updated = self.repo.update_project(project, **updates) if updates else project
        tasks = self.task_repo.list_tasks(user_id)
        return self._enrich_project(updated, tasks)

    def delete_project(self, user_id: UUID, project_id: UUID) -> None:
        project = self.get_project_or_404(user_id, project_id)
        self.repo.delete_project(project)

    def create_milestone(
        self,
        user_id: UUID,
        project_id: UUID,
        payload: MilestoneCreate,
    ) -> Milestone:
        self.get_project_or_404(user_id, project_id)
        return self.repo.create_milestone(user_id, project_id, **payload.model_dump())

    def update_milestone(
        self,
        user_id: UUID,
        project_id: UUID,
        milestone_id: UUID,
        payload: MilestoneUpdate,
    ) -> Milestone:
        milestone = self.repo.get_milestone(user_id, project_id, milestone_id)
        if milestone is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Milestone not found.",
            )
        updates = payload.model_dump(exclude_unset=True)
        if updates.get("is_completed") is True and not milestone.is_completed:
            updates["completed_at"] = _utc_now()
        elif updates.get("is_completed") is False:
            updates["completed_at"] = None
        return self.repo.update_milestone(milestone, **updates) if updates else milestone

    def delete_milestone(
        self,
        user_id: UUID,
        project_id: UUID,
        milestone_id: UUID,
    ) -> None:
        milestone = self.repo.get_milestone(user_id, project_id, milestone_id)
        if milestone is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Milestone not found.",
            )
        self.repo.delete_milestone(milestone)
