from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.task import (
    CalendarEventCreate,
    CalendarEventRead,
    CalendarEventUpdate,
    ConflictCheckRequest,
    ConflictCheckResponse,
)
from app.services.calendar_service import CalendarService

router = APIRouter(prefix="/calendar", tags=["calendar"])


@router.get("/events", response_model=list[CalendarEventRead])
def list_calendar_events(
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CalendarEventRead]:
    now = datetime.now(timezone.utc)
    range_start = start or (now - timedelta(days=7))
    range_end = end or (now + timedelta(days=30))
    return CalendarService(db).list_events(
        current_user.id,
        range_start=range_start,
        range_end=range_end,
    )


@router.post("/events", response_model=CalendarEventRead, status_code=status.HTTP_201_CREATED)
def create_calendar_event(
    payload: CalendarEventCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CalendarEventRead:
    return CalendarService(db).create_event(current_user.id, payload)


@router.patch("/events/{event_id}", response_model=CalendarEventRead)
def update_calendar_event(
    event_id: UUID,
    payload: CalendarEventUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CalendarEventRead:
    return CalendarService(db).update_event(current_user.id, event_id, payload)


@router.delete("/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_calendar_event(
    event_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    CalendarService(db).delete_event(current_user.id, event_id)


@router.post("/conflicts/check", response_model=ConflictCheckResponse)
def check_calendar_conflicts(
    payload: ConflictCheckRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConflictCheckResponse:
    return CalendarService(db).check_conflicts(current_user.id, payload)
