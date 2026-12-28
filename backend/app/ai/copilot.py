import json
from datetime import date, datetime, timezone
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.adaptive_engine.proposal_manager import ProposalManager
from app.ai.context import ContextRetriever
from app.ai.prompts import build_copilot_system_prompt
from app.ai.providers import (
    ChatTurn,
    LLMNotConfiguredError,
    LLMProvider,
    LLMProviderError,
    get_llm_provider,
)
from app.models.copilot import Conversation, CopilotActionProposal, Message
from app.models.user import User
from app.repositories.life_repository import LifeRepository
from app.schemas.adaptive import AdaptationTriggerRequest
from app.schemas.copilot import (
    ConversationCreate,
    ConversationDetailRead,
    MessageRead,
    SendMessageResponse,
)
from app.schemas.life import GoalCreate, MilestoneCreate, ProjectCreate
from app.schemas.task import TaskCreate
from app.services.life_service import LifeService
from app.services.task_service import TaskService


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _extract_json_payload(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    return {"reply": raw.strip(), "intent": "answer_question"}


class CopilotService:
    def __init__(
        self,
        db: Session,
        provider: LLMProvider | None = None,
    ) -> None:
        self.db = db
        self.provider = provider
        self.context_retriever = ContextRetriever(db)
        self.proposal_manager = ProposalManager(db)
        self.life_repo = LifeRepository(db)
        self.life_service = LifeService(db)
        self.task_service = TaskService(db)

    def _resolve_provider(self) -> LLMProvider:
        if self.provider is not None:
            return self.provider
        return get_llm_provider()

    def list_conversations(self, user_id: UUID) -> list[Conversation]:
        stmt = (
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
        )
        return list(self.db.scalars(stmt))

    def create_conversation(self, user_id: UUID, payload: ConversationCreate) -> Conversation:
        conv = Conversation(user_id=user_id, title=payload.title)
        self.db.add(conv)
        self.db.commit()
        self.db.refresh(conv)
        return conv

    def get_conversation_or_404(self, user_id: UUID, conversation_id: UUID) -> Conversation:
        stmt = (
            select(Conversation)
            .options(
                selectinload(Conversation.messages).selectinload(Message.action_proposals)
            )
            .where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
            )
        )
        conv = self.db.scalar(stmt)
        if conv is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found.",
            )
        return conv

    def serialize_message(self, user_id: UUID, msg: Message) -> MessageRead:
        read = MessageRead.model_validate(msg)
        if msg.schedule_proposal_id is not None:
            try:
                read.schedule_proposal = self.proposal_manager.get_proposal_or_404(
                    user_id,
                    msg.schedule_proposal_id,
                )
            except HTTPException:
                read.schedule_proposal = None
        return read

    def get_conversation_detail(
        self,
        user_id: UUID,
        conversation_id: UUID,
    ) -> ConversationDetailRead:
        conv = self.get_conversation_or_404(user_id, conversation_id)
        detail = ConversationDetailRead.model_validate(conv)
        detail.messages = [self.serialize_message(user_id, m) for m in conv.messages]
        return detail

    def delete_conversation(self, user_id: UUID, conversation_id: UUID) -> None:
        conv = self.get_conversation_or_404(user_id, conversation_id)
        self.db.delete(conv)
        self.db.commit()

    def send_message(
        self,
        user: User,
        conversation_id: UUID,
        content: str,
    ) -> SendMessageResponse:
        conv = self.get_conversation_or_404(user.id, conversation_id)

        try:
            provider = self._resolve_provider()
        except LLMNotConfiguredError as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=str(exc),
            ) from exc

        history_turns = [
            ChatTurn(role=m.role, content=m.content)
            for m in conv.messages[-10:]
        ]

        context_json = self.context_retriever.format_context_json(user)
        system_prompt = build_copilot_system_prompt(context_json)

        try:
            raw_output = provider.generate_json(
                system_prompt=system_prompt,
                history=history_turns,
                user_message=content,
            )
        except LLMProviderError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=str(exc),
            ) from exc

        parsed = _extract_json_payload(raw_output)
        reply_text = str(parsed.get("reply") or "").strip() or "I reviewed your LifeOS context."
        intent = str(parsed.get("intent") or "answer_question")

        # Save user message & assistant message
        user_msg = Message(
            user_id=user.id,
            conversation_id=conv.id,
            role="user",
            content=content,
        )
        self.db.add(user_msg)

        if conv.title == "New conversation" and not conv.messages:
            conv.title = content[:60] + ("..." if len(content) > 60 else "")
            self.db.add(conv)

        schedule_proposal_id: UUID | None = None
        replan_trigger = parsed.get("replan_trigger")
        if isinstance(replan_trigger, dict) and replan_trigger.get("event_type"):
            try:
                trig_req = AdaptationTriggerRequest(
                    event_type=replan_trigger["event_type"],
                    title=replan_trigger.get("title"),
                    start_time=replan_trigger.get("start_time"),
                    end_time=replan_trigger.get("end_time"),
                    extra_minutes=replan_trigger.get("extra_minutes"),
                    task_id=replan_trigger.get("task_id"),
                )
                trig_res = self.proposal_manager.trigger_adaptation(user.id, trig_req)
                if trig_res.proposal is not None:
                    schedule_proposal_id = trig_res.proposal.id
            except Exception:
                # If trigger payload from LLM is invalid, keep conversation flowing safely
                schedule_proposal_id = None

        assistant_msg = Message(
            user_id=user.id,
            conversation_id=conv.id,
            role="assistant",
            content=reply_text,
            intent=intent,
            schedule_proposal_id=schedule_proposal_id,
        )
        self.db.add(assistant_msg)
        self.db.flush()

        # Create approval-gated action proposals for tasks or goal breakdowns
        proposed_tasks = parsed.get("proposed_tasks")
        if isinstance(proposed_tasks, list) and len(proposed_tasks) > 0:
            self.db.add(
                CopilotActionProposal(
                    user_id=user.id,
                    message_id=assistant_msg.id,
                    action_type="create_tasks",
                    title=f"Create {len(proposed_tasks)} proposed task(s)",
                    reasoning=reply_text,
                    payload={"tasks": proposed_tasks},
                )
            )

        breakdown = parsed.get("goal_breakdown")
        if isinstance(breakdown, dict) and breakdown.get("project_name"):
            self.db.add(
                CopilotActionProposal(
                    user_id=user.id,
                    message_id=assistant_msg.id,
                    action_type="break_down_goal",
                    title=f"Plan '{breakdown.get('project_name')}'",
                    reasoning=reply_text,
                    payload=breakdown,
                )
            )

        conv.updated_at = _utc_now()
        self.db.add(conv)
        self.db.commit()
        user_msg_id = user_msg.id
        assistant_msg_id = assistant_msg.id
        self.db.expire_all()

        refreshed_conv = self.get_conversation_or_404(user.id, conv.id)
        saved_user_msg = next(m for m in refreshed_conv.messages if m.id == user_msg_id)
        saved_asst_msg = next(m for m in refreshed_conv.messages if m.id == assistant_msg_id)

        return SendMessageResponse(
            user_message=self.serialize_message(user.id, saved_user_msg),
            assistant_message=self.serialize_message(user.id, saved_asst_msg),
        )

    def get_action_proposal_or_404(
        self,
        user_id: UUID,
        proposal_id: UUID,
    ) -> CopilotActionProposal:
        stmt = select(CopilotActionProposal).where(
            CopilotActionProposal.id == proposal_id,
            CopilotActionProposal.user_id == user_id,
        )
        proposal = self.db.scalar(stmt)
        if proposal is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Action proposal not found.",
            )
        return proposal

    def _find_life_area_id(self, user_id: UUID, name: str | None) -> UUID | None:
        if not name:
            return None
        areas = self.life_repo.list_life_areas(user_id)
        lowered = name.strip().lower()
        for area in areas:
            if area.name.lower() == lowered:
                return area.id
        return None

    def approve_action_proposal(
        self,
        user_id: UUID,
        proposal_id: UUID,
    ) -> CopilotActionProposal:
        proposal = self.get_action_proposal_or_404(user_id, proposal_id)
        if proposal.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Action proposal already {proposal.status}.",
            )

        if proposal.action_type == "create_tasks":
            projects = self.life_repo.list_projects(user_id)
            proj_by_name = {p.name.lower(): p.id for p in projects}
            for item in proposal.payload.get("tasks", []):
                if not isinstance(item, dict) or not item.get("title"):
                    continue
                due_raw = item.get("due_date")
                parsed_due = date.fromisoformat(due_raw) if isinstance(due_raw, str) and due_raw else None
                area_id = self._find_life_area_id(user_id, item.get("life_area_name"))
                proj_name = item.get("project_name")
                proj_id = (
                    proj_by_name.get(str(proj_name).strip().lower())
                    if proj_name
                    else None
                )
                prio = item.get("priority")
                if prio not in ("low", "medium", "high", "urgent"):
                    prio = "medium"
                self.task_service.create_task(
                    user_id,
                    TaskCreate(
                        title=str(item["title"]),
                        description=item.get("description"),
                        priority=prio,
                        estimated_duration_minutes=item.get("estimated_duration_minutes"),
                        due_date=parsed_due,
                        life_area_id=area_id,
                        project_id=proj_id,
                    ),
                )

        elif proposal.action_type == "break_down_goal":
            data = proposal.payload
            area_id = self._find_life_area_id(user_id, data.get("life_area_name"))
            goal_id: UUID | None = None
            goal_title = data.get("goal_title")
            if goal_title:
                existing_goals = self.life_repo.list_goals(user_id)
                matched = next(
                    (g for g in existing_goals if g.title.lower() == str(goal_title).strip().lower()),
                    None,
                )
                if matched:
                    goal_id = matched.id
                else:
                    created_goal = self.life_service.create_goal(
                        user_id,
                        GoalCreate(title=str(goal_title), life_area_id=area_id, priority="high"),
                    )
                    goal_id = created_goal.id

            proj = self.life_service.create_project(
                user_id,
                ProjectCreate(
                    name=str(data.get("project_name", "Planned Project")),
                    goal_id=goal_id,
                    life_area_id=area_id,
                    status="in_progress",
                ),
            )
            for idx, ms_title in enumerate(data.get("milestones", [])):
                if isinstance(ms_title, str) and ms_title.strip():
                    self.life_service.create_milestone(
                        user_id,
                        proj.id,
                        MilestoneCreate(title=ms_title.strip(), sort_order=idx),
                    )
            for t in data.get("tasks", []):
                if not isinstance(t, dict) or not t.get("title"):
                    continue
                prio = t.get("priority")
                if prio not in ("low", "medium", "high", "urgent"):
                    prio = "medium"
                self.task_service.create_task(
                    user_id,
                    TaskCreate(
                        title=str(t["title"]),
                        priority=prio,
                        estimated_duration_minutes=t.get("estimated_duration_minutes"),
                        project_id=proj.id,
                        life_area_id=area_id,
                    ),
                )

        proposal.status = "approved"
        proposal.reviewed_at = _utc_now()
        self.db.add(proposal)
        self.db.commit()
        self.db.refresh(proposal)
        return proposal

    def reject_action_proposal(
        self,
        user_id: UUID,
        proposal_id: UUID,
        reason: str | None = None,
    ) -> CopilotActionProposal:
        proposal = self.get_action_proposal_or_404(user_id, proposal_id)
        if proposal.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Action proposal already {proposal.status}.",
            )
        proposal.status = "rejected"
        proposal.rejection_reason = reason
        proposal.reviewed_at = _utc_now()
        self.db.add(proposal)
        self.db.commit()
        self.db.refresh(proposal)
        return proposal
