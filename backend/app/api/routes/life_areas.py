from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.life import (
    LifeAreaCreate,
    LifeAreaNoteCreate,
    LifeAreaNoteRead,
    LifeAreaNoteUpdate,
    LifeAreaRead,
    LifeAreaUpdate,
)
from app.services.life_service import LifeService

router = APIRouter(prefix="/life-areas", tags=["life-areas"])


@router.get("", response_model=list[LifeAreaRead])
def list_life_areas(
    include_archived: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LifeAreaRead]:
    return LifeService(db).list_life_areas(current_user.id, include_archived=include_archived)


@router.post("", response_model=LifeAreaRead, status_code=status.HTTP_201_CREATED)
def create_life_area(
    payload: LifeAreaCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LifeAreaRead:
    return LifeService(db).create_life_area(current_user.id, payload)


@router.patch("/{area_id}", response_model=LifeAreaRead)
def update_life_area(
    area_id: UUID,
    payload: LifeAreaUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LifeAreaRead:
    return LifeService(db).update_life_area(current_user.id, area_id, payload)


@router.delete("/{area_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_life_area(
    area_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    LifeService(db).delete_life_area(current_user.id, area_id)


@router.get("/{area_id}/notes", response_model=list[LifeAreaNoteRead])
def list_area_notes(
    area_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[LifeAreaNoteRead]:
    notes = LifeService(db).list_notes(current_user.id, area_id)
    return [LifeAreaNoteRead.model_validate(n) for n in notes]


@router.post(
    "/{area_id}/notes",
    response_model=LifeAreaNoteRead,
    status_code=status.HTTP_201_CREATED,
)
def create_area_note(
    area_id: UUID,
    payload: LifeAreaNoteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LifeAreaNoteRead:
    note = LifeService(db).create_note(current_user.id, area_id, payload)
    return LifeAreaNoteRead.model_validate(note)


@router.patch("/{area_id}/notes/{note_id}", response_model=LifeAreaNoteRead)
def update_area_note(
    area_id: UUID,
    note_id: UUID,
    payload: LifeAreaNoteUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LifeAreaNoteRead:
    note = LifeService(db).update_note(current_user.id, area_id, note_id, payload)
    return LifeAreaNoteRead.model_validate(note)


@router.delete("/{area_id}/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_area_note(
    area_id: UUID,
    note_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    LifeService(db).delete_note(current_user.id, area_id, note_id)
