from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.adaptive_engine.event_detector import EventDetector
from app.adaptive_engine.impact_analyzer import ImpactAnalyzer
from app.adaptive_engine.priority_engine import PriorityEngine
from app.adaptive_engine.scheduler import AdaptiveScheduler
from app.models.adaptive import AdaptationEvent, ScheduleChange, ScheduleProposal
from app.models.task import CalendarEvent
from app.repositories.life_repository import LifeRepository
from app.repositories.task_calendar_repository import TaskCalendarRepository
from app.repositories.user_repository import UserRepository
from app.schemas.adaptive import AdaptationTriggerRequest, AdaptationTriggerResponse
from app.services.memory_service import MemoryService


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ProposalManager:
    """Coordinates detection, impact analysis, scheduling, persistence, and approvals."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.detector = EventDetector()
        self.impact_analyzer = ImpactAnalyzer()
        self.priority_engine = PriorityEngine()
        self.scheduler = AdaptiveScheduler()
        self.life_repo = LifeRepository(db)
        self.task_repo = TaskCalendarRepository(db)
        self.user_repo = UserRepository(db)

    def trigger_adaptation(
        self,
        user_id: UUID,
        request: AdaptationTriggerRequest,
    ) -> AdaptationTriggerResponse:
        target_task = (
            self.task_repo.get_task(user_id, request.task_id)
            if request.task_id is not None
            else None
        )
        if request.task_id is not None and target_task is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")

        target_event = (
            self.task_repo.get_event(user_id, request.event_id)
            if request.event_id is not None
            else None
        )
        if request.event_id is not None and target_event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Calendar event not found.",
            )

        detected = self.detector.detect(
            request,
            target_task=target_task,
            target_event=target_event,
        )

        # Apply non-destructive deadline update if requested before impact analysis
        if request.event_type == "deadline_changed" and target_task and request.new_due_date:
            self.task_repo.update_task(target_task, due_date=request.new_due_date)

        tasks = self.task_repo.list_tasks(user_id)
        dependencies = self.task_repo.list_dependencies(user_id)
        events = self.task_repo.list_events(user_id)
        projects = self.life_repo.list_projects(user_id)
        goals = self.life_repo.list_goals(user_id)
        prefs = self.user_repo.get_preferences(user_id)

        if not detected.is_significant:
            ev_row = AdaptationEvent(
                user_id=user_id,
                event_type=detected.event_type,
                title=detected.title,
                description=request.description or detected.reason,
                severity=detected.severity,
                payload=request.model_dump(mode="json"),
                impact_summary={"summary": detected.reason},
                status="ignored",
            )
            self.db.add(ev_row)
            self.db.commit()
            self.db.refresh(ev_row)
            return AdaptationTriggerResponse(
                adaptation_needed=False,
                message=detected.reason,
                event=ev_row,
                proposal=None,
            )

        impact = self.impact_analyzer.analyze(
            detected,
            tasks=tasks,
            dependencies=dependencies,
            events=events,
            projects=projects,
            goals=goals,
        )

        scores = self.priority_engine.rank_tasks(
            tasks,
            dependencies=dependencies,
            projects=projects,
            goals=goals,
            reference_date=detected.reference_time.date(),
        )

        plan = self.scheduler.generate_plan(
            detected=detected,
            impact=impact,
            priority_scores=scores,
            tasks=tasks,
            dependencies=dependencies,
            events=events,
            prefs=prefs,
            horizon_days=request.horizon_days,
        )

        ev_row = AdaptationEvent(
            user_id=user_id,
            event_type=detected.event_type,
            title=detected.title,
            description=request.description or detected.reason,
            severity=detected.severity,
            payload=request.model_dump(mode="json"),
            impact_summary=impact.to_dict(),
            status="proposed" if plan.changes else "resolved",
        )
        self.db.add(ev_row)
        self.db.flush()

        proposal_row: ScheduleProposal | None = None
        if plan.changes:
            proposal_row = ScheduleProposal(
                user_id=user_id,
                adaptation_event_id=ev_row.id,
                status="pending",
                summary=plan.summary,
                reasoning=plan.reasoning,
                score=plan.score,
                score_breakdown=plan.score_breakdown,
            )
            self.db.add(proposal_row)
            self.db.flush()

            for ch in plan.changes:
                self.db.add(
                    ScheduleChange(
                        user_id=user_id,
                        proposal_id=proposal_row.id,
                        change_type=ch.change_type,
                        target_type=ch.target_type,
                        target_id=ch.target_id,
                        title=ch.title,
                        reason=ch.reason,
                        original_start=ch.original_start,
                        original_end=ch.original_end,
                        proposed_start=ch.proposed_start,
                        proposed_end=ch.proposed_end,
                        commitment_type=ch.commitment_type,
                        status="pending",
                    )
                )

        self.db.commit()
        self.db.refresh(ev_row)
        if proposal_row is not None:
            proposal_row = self.get_proposal_or_404(user_id, proposal_row.id)

        return AdaptationTriggerResponse(
            adaptation_needed=bool(plan.changes),
            message=(
                "Schedule proposal created. Review and approve changes before applying."
                if plan.changes
                else "No schedule adjustments were necessary."
            ),
            event=ev_row,
            proposal=proposal_row,
        )

    def list_events(self, user_id: UUID) -> list[AdaptationEvent]:
        stmt = (
            select(AdaptationEvent)
            .where(AdaptationEvent.user_id == user_id)
            .order_by(AdaptationEvent.created_at.desc())
        )
        return list(self.db.scalars(stmt))

    def list_proposals(
        self,
        user_id: UUID,
        status_filter: str | None = None,
    ) -> list[ScheduleProposal]:
        stmt = (
            select(ScheduleProposal)
            .options(selectinload(ScheduleProposal.changes))
            .where(ScheduleProposal.user_id == user_id)
        )
        if status_filter:
            stmt = stmt.where(ScheduleProposal.status == status_filter)
        stmt = stmt.order_by(ScheduleProposal.created_at.desc())
        return list(self.db.scalars(stmt))

    def get_proposal_or_404(self, user_id: UUID, proposal_id: UUID) -> ScheduleProposal:
        stmt = (
            select(ScheduleProposal)
            .options(selectinload(ScheduleProposal.changes))
            .where(
                ScheduleProposal.id == proposal_id,
                ScheduleProposal.user_id == user_id,
            )
        )
        proposal = self.db.scalar(stmt)
        if proposal is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Schedule proposal not found.",
            )
        return proposal

    def approve_proposal(
        self,
        user_id: UUID,
        proposal_id: UUID,
        change_ids: list[UUID] | None = None,
    ) -> ScheduleProposal:
        proposal = self.get_proposal_or_404(user_id, proposal_id)
        if proposal.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Proposal has already been {proposal.status}.",
            )

        selected_ids = set(change_ids) if change_ids is not None else None
        approved_count = 0
        rejected_count = 0

        for change in proposal.changes:
            should_apply = selected_ids is None or change.id in selected_ids
            if not should_apply:
                change.status = "rejected"
                rejected_count += 1
                continue

            if change.change_type == "create_block" and change.proposed_start and change.proposed_end:
                is_task_target = change.target_type == "task" and change.target_id is not None
                ev_type = (
                    "rest"
                    if "rest" in change.title.lower() or "unavailable" in change.title.lower()
                    else ("task_block" if is_task_target else "event")
                )
                new_ev = CalendarEvent(
                    user_id=user_id,
                    task_id=change.target_id if is_task_target else None,
                    title=change.title,
                    start_time=change.proposed_start,
                    end_time=change.proposed_end,
                    commitment_type=change.commitment_type,
                    event_type=ev_type,
                )
                self.db.add(new_ev)
                if is_task_target and change.target_id:
                    task = self.task_repo.get_task(user_id, change.target_id)
                    if task:
                        task.scheduled_start = change.proposed_start
                        task.scheduled_end = change.proposed_end
                        self.db.add(task)

            elif change.change_type == "move" and change.target_type == "calendar_event":
                if change.target_id and change.proposed_start and change.proposed_end:
                    ev = self.task_repo.get_event(user_id, change.target_id)
                    if ev:
                        ev.start_time = change.proposed_start
                        ev.end_time = change.proposed_end
                        self.db.add(ev)
                        if ev.task_id:
                            task = self.task_repo.get_task(user_id, ev.task_id)
                            if task:
                                task.scheduled_start = change.proposed_start
                                task.scheduled_end = change.proposed_end
                                self.db.add(task)

            elif change.change_type == "defer" and change.target_type == "task" and change.target_id:
                task = self.task_repo.get_task(user_id, change.target_id)
                if task and task.status not in ("completed", "cancelled"):
                    task.status = "deferred"
                    task.postpone_count = (task.postpone_count or 0) + 1
                    self.db.add(task)

            change.status = "approved"
            approved_count += 1

        if approved_count == 0:
            proposal.status = "rejected"
        elif rejected_count > 0:
            proposal.status = "partially_approved"
        else:
            proposal.status = "approved"

        proposal.reviewed_at = _utc_now()
        event = self.db.scalar(
            select(AdaptationEvent).where(AdaptationEvent.id == proposal.adaptation_event_id)
        )
        if event:
            event.status = "resolved"
            self.db.add(event)

        self.db.add(proposal)
        self.db.commit()
        return self.get_proposal_or_404(user_id, proposal.id)

    def reject_proposal(
        self,
        user_id: UUID,
        proposal_id: UUID,
        reason: str | None = None,
    ) -> ScheduleProposal:
        proposal = self.get_proposal_or_404(user_id, proposal_id)
        if proposal.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Proposal has already been {proposal.status}.",
            )

        proposal.status = "rejected"
        proposal.rejection_reason = reason
        proposal.reviewed_at = _utc_now()
        for change in proposal.changes:
            change.status = "rejected"

        event = self.db.scalar(
            select(AdaptationEvent).where(AdaptationEvent.id == proposal.adaptation_event_id)
        )
        if event:
            event.status = "resolved"
            self.db.add(event)

        self.db.add(proposal)
        self.db.commit()
        if reason and reason.strip():
            MemoryService(self.db).record_feedback_memory(
                user_id,
                key=f"Rejected: {proposal.summary[:90]}",
                content=reason.strip(),
                category="feedback",
                source="adaptive_feedback",
            )
        return self.get_proposal_or_404(user_id, proposal.id)
