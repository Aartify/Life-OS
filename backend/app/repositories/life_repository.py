from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.life import (
    DEFAULT_LIFE_AREAS,
    Goal,
    LifeArea,
    LifeAreaNote,
    Milestone,
    Project,
)


class LifeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_life_areas(self, user_id: UUID, include_archived: bool = False) -> list[LifeArea]:
        stmt = select(LifeArea).where(LifeArea.user_id == user_id)
        if not include_archived:
            stmt = stmt.where(LifeArea.is_archived.is_(False))
        stmt = stmt.order_by(LifeArea.is_default.desc(), LifeArea.name.asc())
        return list(self.db.scalars(stmt))

    def get_life_area(self, user_id: UUID, area_id: UUID) -> LifeArea | None:
        stmt = select(LifeArea).where(LifeArea.id == area_id, LifeArea.user_id == user_id)
        return self.db.scalar(stmt)

    def seed_default_life_areas(self, user_id: UUID, *, commit: bool = True) -> list[LifeArea]:
        existing = self.list_life_areas(user_id, include_archived=True)
        if existing:
            return existing
        items = [
            LifeArea(
                user_id=user_id,
                name=name,
                color=color,
                description=description,
                is_default=True,
            )
            for name, color, description in DEFAULT_LIFE_AREAS
        ]
        self.db.add_all(items)
        if commit:
            self.db.commit()
            for item in items:
                self.db.refresh(item)
        else:
            self.db.flush()
        return items

    def create_life_area(self, user_id: UUID, **fields: object) -> LifeArea:
        area = LifeArea(user_id=user_id, is_default=False, **fields)
        self.db.add(area)
        self.db.commit()
        self.db.refresh(area)
        return area

    def update_life_area(self, area: LifeArea, **fields: object) -> LifeArea:
        for key, value in fields.items():
            setattr(area, key, value)
        self.db.add(area)
        self.db.commit()
        self.db.refresh(area)
        return area

    def delete_life_area(self, area: LifeArea) -> None:
        self.db.delete(area)
        self.db.commit()

    def list_notes(self, user_id: UUID, area_id: UUID) -> list[LifeAreaNote]:
        stmt = (
            select(LifeAreaNote)
            .where(LifeAreaNote.user_id == user_id, LifeAreaNote.life_area_id == area_id)
            .order_by(LifeAreaNote.is_important_date.desc(), LifeAreaNote.created_at.desc())
        )
        return list(self.db.scalars(stmt))

    def get_note(self, user_id: UUID, area_id: UUID, note_id: UUID) -> LifeAreaNote | None:
        stmt = select(LifeAreaNote).where(
            LifeAreaNote.id == note_id,
            LifeAreaNote.life_area_id == area_id,
            LifeAreaNote.user_id == user_id,
        )
        return self.db.scalar(stmt)

    def create_note(self, user_id: UUID, area_id: UUID, **fields: object) -> LifeAreaNote:
        note = LifeAreaNote(user_id=user_id, life_area_id=area_id, **fields)
        self.db.add(note)
        self.db.commit()
        self.db.refresh(note)
        return note

    def update_note(self, note: LifeAreaNote, **fields: object) -> LifeAreaNote:
        for key, value in fields.items():
            setattr(note, key, value)
        self.db.add(note)
        self.db.commit()
        self.db.refresh(note)
        return note

    def delete_note(self, note: LifeAreaNote) -> None:
        self.db.delete(note)
        self.db.commit()

    # Goals
    def list_goals(self, user_id: UUID, life_area_id: UUID | None = None) -> list[Goal]:
        stmt = select(Goal).where(Goal.user_id == user_id)
        if life_area_id is not None:
            stmt = stmt.where(Goal.life_area_id == life_area_id)
        stmt = stmt.order_by(Goal.created_at.desc())
        return list(self.db.scalars(stmt))

    def get_goal(self, user_id: UUID, goal_id: UUID) -> Goal | None:
        stmt = select(Goal).where(Goal.id == goal_id, Goal.user_id == user_id)
        return self.db.scalar(stmt)

    def create_goal(self, user_id: UUID, **fields: object) -> Goal:
        goal = Goal(user_id=user_id, **fields)
        self.db.add(goal)
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def update_goal(self, goal: Goal, **fields: object) -> Goal:
        for key, value in fields.items():
            setattr(goal, key, value)
        self.db.add(goal)
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def delete_goal(self, goal: Goal) -> None:
        self.db.delete(goal)
        self.db.commit()

    # Projects & Milestones
    def list_projects(
        self,
        user_id: UUID,
        goal_id: UUID | None = None,
        life_area_id: UUID | None = None,
    ) -> list[Project]:
        stmt = (
            select(Project)
            .options(selectinload(Project.milestones))
            .where(Project.user_id == user_id)
        )
        if goal_id is not None:
            stmt = stmt.where(Project.goal_id == goal_id)
        if life_area_id is not None:
            stmt = stmt.where(Project.life_area_id == life_area_id)
        stmt = stmt.order_by(Project.created_at.desc())
        return list(self.db.scalars(stmt))

    def get_project(self, user_id: UUID, project_id: UUID) -> Project | None:
        stmt = (
            select(Project)
            .options(selectinload(Project.milestones))
            .where(Project.id == project_id, Project.user_id == user_id)
        )
        return self.db.scalar(stmt)

    def create_project(self, user_id: UUID, **fields: object) -> Project:
        project = Project(user_id=user_id, **fields)
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return self.get_project(user_id, project.id) or project

    def update_project(self, project: Project, **fields: object) -> Project:
        for key, value in fields.items():
            setattr(project, key, value)
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return self.get_project(project.user_id, project.id) or project

    def delete_project(self, project: Project) -> None:
        self.db.delete(project)
        self.db.commit()

    def get_milestone(
        self,
        user_id: UUID,
        project_id: UUID,
        milestone_id: UUID,
    ) -> Milestone | None:
        stmt = select(Milestone).where(
            Milestone.id == milestone_id,
            Milestone.project_id == project_id,
            Milestone.user_id == user_id,
        )
        return self.db.scalar(stmt)

    def get_milestone_by_id(self, user_id: UUID, milestone_id: UUID) -> Milestone | None:
        stmt = select(Milestone).where(
            Milestone.id == milestone_id,
            Milestone.user_id == user_id,
        )
        return self.db.scalar(stmt)

    def create_milestone(self, user_id: UUID, project_id: UUID, **fields: object) -> Milestone:
        milestone = Milestone(user_id=user_id, project_id=project_id, **fields)
        self.db.add(milestone)
        self.db.commit()
        self.db.refresh(milestone)
        return milestone

    def update_milestone(self, milestone: Milestone, **fields: object) -> Milestone:
        for key, value in fields.items():
            setattr(milestone, key, value)
        self.db.add(milestone)
        self.db.commit()
        self.db.refresh(milestone)
        return milestone

    def delete_milestone(self, milestone: Milestone) -> None:
        self.db.delete(milestone)
        self.db.commit()
