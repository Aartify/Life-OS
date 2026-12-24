from datetime import date, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.task import CalendarEvent, Habit, HabitLog, Task, TaskDependency


class TaskCalendarRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # Tasks
    def list_tasks(
        self,
        user_id: UUID,
        *,
        status: str | None = None,
        priority: str | None = None,
        project_id: UUID | None = None,
        life_area_id: UUID | None = None,
    ) -> list[Task]:
        stmt = select(Task).where(Task.user_id == user_id)
        if status is not None:
            stmt = stmt.where(Task.status == status)
        if priority is not None:
            stmt = stmt.where(Task.priority == priority)
        if project_id is not None:
            stmt = stmt.where(Task.project_id == project_id)
        if life_area_id is not None:
            stmt = stmt.where(Task.life_area_id == life_area_id)
        stmt = stmt.order_by(Task.created_at.desc())
        return list(self.db.scalars(stmt))

    def get_task(self, user_id: UUID, task_id: UUID) -> Task | None:
        stmt = select(Task).where(Task.id == task_id, Task.user_id == user_id)
        return self.db.scalar(stmt)

    def create_task(self, user_id: UUID, **fields: object) -> Task:
        task = Task(user_id=user_id, **fields)
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def update_task(self, task: Task, **fields: object) -> Task:
        for key, value in fields.items():
            setattr(task, key, value)
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def delete_task(self, task: Task) -> None:
        self.db.delete(task)
        self.db.commit()

    def list_dependencies(self, user_id: UUID) -> list[TaskDependency]:
        stmt = select(TaskDependency).where(TaskDependency.user_id == user_id)
        return list(self.db.scalars(stmt))

    def get_dependency(
        self,
        user_id: UUID,
        task_id: UUID,
        depends_on_task_id: UUID,
    ) -> TaskDependency | None:
        stmt = select(TaskDependency).where(
            TaskDependency.user_id == user_id,
            TaskDependency.task_id == task_id,
            TaskDependency.depends_on_task_id == depends_on_task_id,
        )
        return self.db.scalar(stmt)

    def add_dependency(
        self,
        user_id: UUID,
        task_id: UUID,
        depends_on_task_id: UUID,
    ) -> TaskDependency:
        dep = TaskDependency(
            user_id=user_id,
            task_id=task_id,
            depends_on_task_id=depends_on_task_id,
        )
        self.db.add(dep)
        self.db.commit()
        self.db.refresh(dep)
        return dep

    def remove_dependency(self, dep: TaskDependency) -> None:
        self.db.delete(dep)
        self.db.commit()

    # Calendar Events
    def list_events(self, user_id: UUID) -> list[CalendarEvent]:
        stmt = (
            select(CalendarEvent)
            .where(CalendarEvent.user_id == user_id)
            .order_by(CalendarEvent.start_time.asc())
        )
        return list(self.db.scalars(stmt))

    def list_events_for_range(
        self,
        user_id: UUID,
        range_end: datetime,
    ) -> list[CalendarEvent]:
        stmt = (
            select(CalendarEvent)
            .where(
                CalendarEvent.user_id == user_id,
                CalendarEvent.start_time <= range_end,
            )
            .order_by(CalendarEvent.start_time.asc())
        )
        return list(self.db.scalars(stmt))

    def get_event(self, user_id: UUID, event_id: UUID) -> CalendarEvent | None:
        stmt = select(CalendarEvent).where(
            CalendarEvent.id == event_id,
            CalendarEvent.user_id == user_id,
        )
        return self.db.scalar(stmt)

    def create_event(self, user_id: UUID, **fields: object) -> CalendarEvent:
        event = CalendarEvent(user_id=user_id, **fields)
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def update_event(self, event: CalendarEvent, **fields: object) -> CalendarEvent:
        for key, value in fields.items():
            setattr(event, key, value)
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def delete_event(self, event: CalendarEvent) -> None:
        self.db.delete(event)
        self.db.commit()

    # Habits
    def list_habits(self, user_id: UUID, include_inactive: bool = False) -> list[Habit]:
        stmt = (
            select(Habit)
            .options(selectinload(Habit.logs))
            .where(Habit.user_id == user_id)
        )
        if not include_inactive:
            stmt = stmt.where(Habit.is_active.is_(True))
        stmt = stmt.order_by(Habit.created_at.asc())
        return list(self.db.scalars(stmt))

    def get_habit(self, user_id: UUID, habit_id: UUID) -> Habit | None:
        stmt = (
            select(Habit)
            .options(selectinload(Habit.logs))
            .where(Habit.id == habit_id, Habit.user_id == user_id)
        )
        return self.db.scalar(stmt)

    def create_habit(self, user_id: UUID, **fields: object) -> Habit:
        habit = Habit(user_id=user_id, **fields)
        self.db.add(habit)
        self.db.commit()
        return self.get_habit(user_id, habit.id) or habit

    def update_habit(self, habit: Habit, **fields: object) -> Habit:
        for key, value in fields.items():
            setattr(habit, key, value)
        self.db.add(habit)
        self.db.commit()
        return self.get_habit(habit.user_id, habit.id) or habit

    def delete_habit(self, habit: Habit) -> None:
        self.db.delete(habit)
        self.db.commit()

    def upsert_habit_log(
        self,
        user_id: UUID,
        habit_id: UUID,
        log_date: date,
        completed: bool,
        notes: str | None,
    ) -> HabitLog:
        stmt = select(HabitLog).where(
            HabitLog.user_id == user_id,
            HabitLog.habit_id == habit_id,
            HabitLog.log_date == log_date,
        )
        existing = self.db.scalar(stmt)
        if existing is not None:
            existing.completed = completed
            if notes is not None:
                existing.notes = notes
            self.db.add(existing)
            self.db.commit()
            self.db.refresh(existing)
            return existing

        log = HabitLog(
            user_id=user_id,
            habit_id=habit_id,
            log_date=log_date,
            completed=completed,
            notes=notes,
        )
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log
