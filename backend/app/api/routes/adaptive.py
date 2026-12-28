from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.adaptive_engine.proposal_manager import ProposalManager
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.adaptive import (
    AdaptationEventRead,
    AdaptationTriggerRequest,
    AdaptationTriggerResponse,
    ProposalApproveRequest,
    ProposalRejectRequest,
    ScheduleProposalRead,
)

router = APIRouter(prefix="/adaptive", tags=["adaptive-engine"])


@router.post(
    "/events",
    response_model=AdaptationTriggerResponse,
    status_code=status.HTTP_201_CREATED,
)
def trigger_adaptation_event(
    payload: AdaptationTriggerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AdaptationTriggerResponse:
    return ProposalManager(db).trigger_adaptation(current_user.id, payload)


@router.get("/events", response_model=list[AdaptationEventRead])
def list_adaptation_events(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AdaptationEventRead]:
    events = ProposalManager(db).list_events(current_user.id)
    return [AdaptationEventRead.model_validate(ev) for ev in events]


@router.get("/proposals", response_model=list[ScheduleProposalRead])
def list_proposals(
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ScheduleProposalRead]:
    proposals = ProposalManager(db).list_proposals(current_user.id, status_filter=status_filter)
    return [ScheduleProposalRead.model_validate(p) for p in proposals]


@router.post("/proposals/{proposal_id}/approve", response_model=ScheduleProposalRead)
def approve_proposal(
    proposal_id: UUID,
    payload: ProposalApproveRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScheduleProposalRead:
    proposal = ProposalManager(db).approve_proposal(
        current_user.id,
        proposal_id,
        change_ids=payload.change_ids if payload else None,
    )
    return ScheduleProposalRead.model_validate(proposal)


@router.post("/proposals/{proposal_id}/reject", response_model=ScheduleProposalRead)
def reject_proposal(
    proposal_id: UUID,
    payload: ProposalRejectRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScheduleProposalRead:
    proposal = ProposalManager(db).reject_proposal(
        current_user.id,
        proposal_id,
        reason=payload.reason if payload else None,
    )
    return ScheduleProposalRead.model_validate(proposal)
