from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

from app.models.task import CalendarEvent, Task
from app.schemas.adaptive import AdaptationTriggerRequest
from app.services.calendar_service import to_utc


@dataclass
class DetectedEvent:
    event_type: str
    title: str
    severity: str
    is_significant: bool
    reason: str
    reference_time: datetime
    window_start: datetime | None = None
    window_end: datetime | None = None
    target_task_id: UUID | None = None
    target_event_id: UUID | None = None
    target_project_id: UUID | None = None
    extra_minutes: int = 0


class EventDetector:
    """Classify incoming schedule triggers and filter out trivial noise."""

    MIN_SIGNIFICANT_OVERRUN_MINUTES = 10

    def detect(
        self,
        request: AdaptationTriggerRequest,
        *,
        target_task: Task | None = None,
        target_event: CalendarEvent | None = None,
    ) -> DetectedEvent:
        now = to_utc(request.reference_time) if request.reference_time else datetime.now(timezone.utc)
        etype = request.event_type

        if etype == "duration_overrun":
            extra = request.extra_minutes or 30
            significant = extra >= self.MIN_SIGNIFICANT_OVERRUN_MINUTES
            title = request.title or (
                f"Task overrun: {target_task.title}" if target_task else f"Duration overrun (+{extra}m)"
            )
            return DetectedEvent(
                event_type=etype,
                title=title,
                severity="high" if extra >= 60 else "medium",
                is_significant=significant,
                reason=(
                    f"Overrun of {extra} minutes exceeds the {self.MIN_SIGNIFICANT_OVERRUN_MINUTES}-minute threshold."
                    if significant
                    else f"Overrun of {extra} minutes is minor; no schedule reshuffle needed."
                ),
                reference_time=now,
                target_task_id=request.task_id,
                extra_minutes=extra,
            )

        if etype == "user_unavailable":
            w_start = to_utc(request.start_time) if request.start_time else now
            w_end = to_utc(request.end_time) if request.end_time else (w_start + timedelta(hours=2))
            title = request.title or "Protected rest / unavailable time"
            return DetectedEvent(
                event_type=etype,
                title=title,
                severity="high",
                is_significant=True,
                reason="User availability changed; affected flexible blocks should be rebalanced.",
                reference_time=now,
                window_start=w_start,
                window_end=w_end,
            )

        if etype == "new_commitment":
            w_start = to_utc(request.start_time) if request.start_time else now
            w_end = to_utc(request.end_time) if request.end_time else (w_start + timedelta(hours=1))
            title = request.title or "Unexpected new commitment"
            return DetectedEvent(
                event_type=etype,
                title=title,
                severity="high",
                is_significant=True,
                reason="New commitment added; checking overlapping blocks and deadlines.",
                reference_time=now,
                window_start=w_start,
                window_end=w_end,
            )

        if etype == "meeting_cancelled":
            w_start = to_utc(target_event.start_time) if target_event else (
                to_utc(request.start_time) if request.start_time else now
            )
            w_end = to_utc(target_event.end_time) if target_event else (
                to_utc(request.end_time) if request.end_time else (w_start + timedelta(hours=1))
            )
            title = request.title or (
                f"Cancelled: {target_event.title}" if target_event else "Meeting cancelled"
            )
            return DetectedEvent(
                event_type=etype,
                title=title,
                severity="low",
                is_significant=True,
                reason="Freed calendar capacity can pull high-priority tasks earlier.",
                reference_time=now,
                window_start=w_start,
                window_end=w_end,
                target_event_id=request.event_id,
            )

        if etype == "missed_task":
            title = request.title or (
                f"Missed task: {target_task.title}" if target_task else "Missed task replanning"
            )
            return DetectedEvent(
                event_type=etype,
                title=title,
                severity="medium",
                is_significant=True,
                reason="Unfinished task needs a realistic new slot without overloading tomorrow.",
                reference_time=now,
                target_task_id=request.task_id,
            )

        if etype == "deadline_changed":
            title = request.title or (
                f"Deadline updated: {target_task.title}" if target_task else "Deadline changed"
            )
            return DetectedEvent(
                event_type=etype,
                title=title,
                severity="high",
                is_significant=True,
                reason="Changed deadline alters urgency ranking and downstream dependencies.",
                reference_time=now,
                target_task_id=request.task_id,
            )

        if etype in ("milestone_changed", "dependency_changed"):
            title = request.title or f"{etype.replace('_', ' ').title()}"
            return DetectedEvent(
                event_type=etype,
                title=title,
                severity="medium",
                is_significant=True,
                reason="Project structure or dependency order changed; validating schedule order.",
                reference_time=now,
                target_task_id=request.task_id,
                target_project_id=request.project_id,
            )

        # manual_replan
        return DetectedEvent(
            event_type="manual_replan",
            title=request.title or "Manual schedule rebalancing",
            severity="medium",
            is_significant=True,
            reason="User requested an adaptive schedule review.",
            reference_time=now,
            target_task_id=request.task_id,
            target_project_id=request.project_id,
        )
