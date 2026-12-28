from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.memory_insights import (
    StructuredMemoryCreate,
    StructuredMemoryRead,
    StructuredMemoryUpdate,
)
from app.services.memory_service import MemoryService

router = APIRouter(prefix="/memory", tags=["memory"])


@router.get("", response_model=list[StructuredMemoryRead])
def list_memories(
    active_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[StructuredMemoryRead]:
    items = MemoryService(db).list_memories(current_user.id, active_only=active_only)
    return [StructuredMemoryRead.model_validate(item) for item in items]


@router.post("", response_model=StructuredMemoryRead, status_code=status.HTTP_201_CREATED)
def create_memory(
    payload: StructuredMemoryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StructuredMemoryRead:
    item = MemoryService(db).create_memory(current_user.id, payload)
    return StructuredMemoryRead.model_validate(item)


@router.patch("/{memory_id}", response_model=StructuredMemoryRead)
def update_memory(
    memory_id: UUID,
    payload: StructuredMemoryUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StructuredMemoryRead:
    item = MemoryService(db).update_memory(current_user.id, memory_id, payload)
    return StructuredMemoryRead.model_validate(item)


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(
    memory_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    MemoryService(db).delete_memory(current_user.id, memory_id)


@router.delete("", status_code=status.HTTP_200_OK)
def clear_all_memories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    deleted = MemoryService(db).clear_all_memories(current_user.id)
    return {"deleted_count": deleted}
