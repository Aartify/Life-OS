from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.task import HabitCreate, HabitLogRequest, HabitRead, HabitUpdate
from app.services.habit_service import HabitService

router = APIRouter(prefix="/habits", tags=["habits"])


@router.get("", response_model=list[HabitRead])
def list_habits(
    include_inactive: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[HabitRead]:
    return HabitService(db).list_habits(current_user.id, include_inactive=include_inactive)


@router.post("", response_model=HabitRead, status_code=status.HTTP_201_CREATED)
def create_habit(
    payload: HabitCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitRead:
    return HabitService(db).create_habit(current_user.id, payload)


@router.patch("/{habit_id}", response_model=HabitRead)
def update_habit(
    habit_id: UUID,
    payload: HabitUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitRead:
    return HabitService(db).update_habit(current_user.id, habit_id, payload)


@router.delete("/{habit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_habit(
    habit_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    HabitService(db).delete_habit(current_user.id, habit_id)


@router.post("/{habit_id}/logs", response_model=HabitRead)
def log_habit(
    habit_id: UUID,
    payload: HabitLogRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitRead:
    return HabitService(db).log_habit(current_user.id, habit_id, payload)
