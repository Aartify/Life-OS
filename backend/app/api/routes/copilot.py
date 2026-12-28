from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.ai.copilot import CopilotService
from app.api.deps import get_current_user
from app.core.config import settings
from app.database.session import get_db
from app.models.user import User
from app.schemas.copilot import (
    ActionRejectRequest,
    ConversationCreate,
    ConversationDetailRead,
    ConversationRead,
    CopilotActionProposalRead,
    SendMessageRequest,
    SendMessageResponse,
)

router = APIRouter(prefix="/copilot", tags=["copilot"])


def get_copilot_service(db: Session = Depends(get_db)) -> CopilotService:
    return CopilotService(db)


@router.get("/status")
def copilot_status() -> dict[str, object]:
    """Report AI Copilot configuration status without leaking secrets."""
    return {
        "configured": settings.llm_configured,
        "provider": settings.llm_provider,
        "model": settings.llm_model or None,
        "message": (
            f"AI Copilot connected via {settings.llm_provider}."
            if settings.llm_configured
            else "No LLM API key is configured. Set LLM_PROVIDER and LLM_API_KEY in .env to enable AI Copilot."
        ),
    }


@router.get("/conversations", response_model=list[ConversationRead])
def list_conversations(
    current_user: User = Depends(get_current_user),
    service: CopilotService = Depends(get_copilot_service),
) -> list[ConversationRead]:
    convs = service.list_conversations(current_user.id)
    return [ConversationRead.model_validate(c) for c in convs]


@router.post(
    "/conversations",
    response_model=ConversationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(
    payload: ConversationCreate,
    current_user: User = Depends(get_current_user),
    service: CopilotService = Depends(get_copilot_service),
) -> ConversationRead:
    conv = service.create_conversation(current_user.id, payload)
    return ConversationRead.model_validate(conv)


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailRead)
def get_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    service: CopilotService = Depends(get_copilot_service),
) -> ConversationDetailRead:
    return service.get_conversation_detail(current_user.id, conversation_id)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    service: CopilotService = Depends(get_copilot_service),
) -> None:
    service.delete_conversation(current_user.id, conversation_id)


@router.post("/conversations/{conversation_id}/messages", response_model=SendMessageResponse)
def send_message(
    conversation_id: UUID,
    payload: SendMessageRequest,
    current_user: User = Depends(get_current_user),
    service: CopilotService = Depends(get_copilot_service),
) -> SendMessageResponse:
    return service.send_message(current_user, conversation_id, payload.content)


@router.post(
    "/action-proposals/{proposal_id}/approve",
    response_model=CopilotActionProposalRead,
)
def approve_action_proposal(
    proposal_id: UUID,
    current_user: User = Depends(get_current_user),
    service: CopilotService = Depends(get_copilot_service),
) -> CopilotActionProposalRead:
    prop = service.approve_action_proposal(current_user.id, proposal_id)
    return CopilotActionProposalRead.model_validate(prop)


@router.post(
    "/action-proposals/{proposal_id}/reject",
    response_model=CopilotActionProposalRead,
)
def reject_action_proposal(
    proposal_id: UUID,
    payload: ActionRejectRequest | None = None,
    current_user: User = Depends(get_current_user),
    service: CopilotService = Depends(get_copilot_service),
) -> CopilotActionProposalRead:
    prop = service.reject_action_proposal(
        current_user.id,
        proposal_id,
        reason=payload.reason if payload else None,
    )
    return CopilotActionProposalRead.model_validate(prop)
