from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.memory import StructuredMemory
from app.schemas.memory_insights import StructuredMemoryCreate, StructuredMemoryUpdate


class MemoryService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_memories(
        self,
        user_id: UUID,
        *,
        active_only: bool = False,
    ) -> list[StructuredMemory]:
        stmt = select(StructuredMemory).where(StructuredMemory.user_id == user_id)
        if active_only:
            stmt = stmt.where(StructuredMemory.is_active.is_(True))
        stmt = stmt.order_by(StructuredMemory.updated_at.desc())
        return list(self.db.scalars(stmt))

    def get_memory_or_404(self, user_id: UUID, memory_id: UUID) -> StructuredMemory:
        stmt = select(StructuredMemory).where(
            StructuredMemory.id == memory_id,
            StructuredMemory.user_id == user_id,
        )
        mem = self.db.scalar(stmt)
        if mem is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Memory entry not found.",
            )
        return mem

    def create_memory(
        self,
        user_id: UUID,
        payload: StructuredMemoryCreate,
        *,
        source: str = "manual",
    ) -> StructuredMemory:
        mem = StructuredMemory(
            user_id=user_id,
            category=payload.category,
            key=payload.key,
            content=payload.content,
            source=source,
            is_active=True,
        )
        self.db.add(mem)
        self.db.commit()
        self.db.refresh(mem)
        return mem

    def record_feedback_memory(
        self,
        user_id: UUID,
        *,
        key: str,
        content: str,
        category: str = "feedback",
        source: str = "adaptive_feedback",
    ) -> StructuredMemory:
        mem = StructuredMemory(
            user_id=user_id,
            category=category,
            key=key[:140],
            content=content[:1000],
            source=source,
            is_active=True,
        )
        self.db.add(mem)
        self.db.commit()
        self.db.refresh(mem)
        return mem

    def update_memory(
        self,
        user_id: UUID,
        memory_id: UUID,
        payload: StructuredMemoryUpdate,
    ) -> StructuredMemory:
        mem = self.get_memory_or_404(user_id, memory_id)
        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(mem, field, value)
        self.db.add(mem)
        self.db.commit()
        self.db.refresh(mem)
        return mem

    def delete_memory(self, user_id: UUID, memory_id: UUID) -> None:
        mem = self.get_memory_or_404(user_id, memory_id)
        self.db.delete(mem)
        self.db.commit()

    def clear_all_memories(self, user_id: UUID) -> int:
        res = self.db.execute(
            delete(StructuredMemory).where(StructuredMemory.user_id == user_id)
        )
        self.db.commit()
        return int(res.rowcount or 0)
