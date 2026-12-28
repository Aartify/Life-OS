from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID

from app.adaptive_engine.conflict_detector import EngineConflictDetector, TimeSlot
from app.adaptive_engine.event_detector import DetectedEvent
from app.adaptive_engine.impact_analyzer import ImpactReport
from app.adaptive_engine.priority_engine import TaskPriorityScore
from app.models.task import CalendarEvent, Task, TaskDependency
from app.models.user import UserPreferences
from app.services.calendar_service import to_utc


def _parse_hhmm(value: str) -> time:
    hh, mm = value.split(":")
    return time(int(hh), int(mm))


@dataclass
class ProposedChangeSpec:
    change_type: str  # move | defer | keep | create_block
    target_type: str  # calendar_event | task
    target_id: UUID | None
    title: str
    reason: str
    original_start: datetime | None = None
    original_end: datetime | None = None
    proposed_start: datetime | None = None
    proposed_end: datetime | None = None
    commitment_type: str = "flexible"
    event_type: str = "task_block"


@dataclass
class SchedulePlan:
    summary: str
    reasoning: str
    score: float
    score_breakdown: dict[str, float]
    changes: list[ProposedChangeSpec] = field(default_factory=list)


@dataclass
class _SchedulableUnit:
    unit_key: str
    target_type: str
    target_id: UUID
    title: str
    duration_minutes: int
    priority_score: float
    due_date: date | None
    original_start: datetime | None
    original_end: datetime | None
    task_id: UUID | None
    prereq_task_ids: list[UUID]
    is_displaced: bool = False


class AdaptiveScheduler:
    """Rule-based weighted scoring scheduler that respects hard constraints."""

    def __init__(self) -> None:
        self.conflicts = EngineConflictDetector()

    def _topological_order(
        self,
        units: list[_SchedulableUnit],
    ) -> list[_SchedulableUnit]:
        """Order units so prerequisites precede dependents, breaking ties by priority score."""
        by_task_id = {u.task_id: u for u in units if u.task_id is not None}
        remaining = list(units)
        ordered: list[_SchedulableUnit] = []
        placed_task_ids: set[UUID] = set()

        while remaining:
            ready = [
                u
                for u in remaining
                if all(
                    pid not in by_task_id or pid in placed_task_ids
                    for pid in u.prereq_task_ids
                )
            ]
            if not ready:
                ready = remaining
            ready.sort(key=lambda u: (-u.priority_score, u.duration_minutes))
            chosen = ready[0]
            ordered.append(chosen)
            if chosen.task_id is not None:
                placed_task_ids.add(chosen.task_id)
            remaining.remove(chosen)
        return ordered

    def generate_plan(
        self,
        *,
        detected: DetectedEvent,
        impact: ImpactReport,
        priority_scores: dict[UUID, TaskPriorityScore],
        tasks: list[Task],
        dependencies: list[TaskDependency],
        events: list[CalendarEvent],
        prefs: UserPreferences | None,
        horizon_days: int = 5,
    ) -> SchedulePlan:
        zone = self.conflicts.get_zone(prefs)
        ref_utc = detected.reference_time
        range_end = ref_utc + timedelta(days=horizon_days)

        tasks_by_id = {t.id: t for t in tasks}
        events_by_id = {e.id: e for e in events}
        prereqs_by_task: dict[UUID, list[UUID]] = defaultdict(list)
        for dep in dependencies:
            prereqs_by_task[dep.task_id].append(dep.depends_on_task_id)

        buffer_minutes = prefs.rest_buffer_minutes if prefs else 15
        daily_capacity = prefs.daily_focus_minutes if prefs else 240
        work_start_t = _parse_hhmm(prefs.work_start_time if prefs else "09:00")
        work_end_t = _parse_hhmm(prefs.work_end_time if prefs else "17:00")

        changes: list[ProposedChangeSpec] = []
        extra_blocked: list[TimeSlot] = []
        displaced_event_ids = set(impact.displaced_flexible_event_ids)

        # 1. Include the new unavailability or new commitment block itself as a proposal change
        if detected.event_type in ("user_unavailable", "new_commitment") and (
            detected.window_start and detected.window_end
        ):
            ev_type = "rest" if detected.event_type == "user_unavailable" else "event"
            changes.append(
                ProposedChangeSpec(
                    change_type="create_block",
                    target_type="calendar_event",
                    target_id=None,
                    title=detected.title,
                    reason=(
                        "Protects requested rest/unavailable time."
                        if ev_type == "rest"
                        else "Reserves time for the new commitment."
                    ),
                    proposed_start=detected.window_start,
                    proposed_end=detected.window_end,
                    commitment_type="fixed",
                    event_type=ev_type,
                )
            )
            extra_blocked.append(
                TimeSlot(
                    start=detected.window_start,
                    end=detected.window_end,
                    label=detected.title,
                    is_fixed=True,
                )
            )

        # Exclude cancelled meeting from occupied slots
        excluded_event_ids = set(displaced_event_ids)
        if detected.event_type == "meeting_cancelled" and detected.target_event_id:
            excluded_event_ids.add(detected.target_event_id)

        occupied = self.conflicts.build_blocked_intervals(
            range_start=ref_utc,
            range_end=range_end,
            events=events,
            prefs=prefs,
            exclude_event_ids=excluded_event_ids,
            extra_blocked=extra_blocked,
        )

        # Track existing flexible minutes per local day so we don't overload a single day
        day_minutes_used: dict[date, int] = defaultdict(int)
        for ev in events:
            if ev.id in excluded_event_ids or ev.event_type in ("rest", "unavailable"):
                continue
            ev_start = to_utc(ev.start_time)
            ev_end = to_utc(ev.end_time)
            if ref_utc <= ev_start < range_end:
                d_key = ev_start.astimezone(zone).date()
                day_minutes_used[d_key] += int((ev_end - ev_start).total_seconds() // 60)

        # 2. Gather schedulable units: displaced flexible events + affected unscheduled tasks
        units: list[_SchedulableUnit] = []
        covered_task_ids: set[UUID] = set()

        for ev_id in impact.displaced_flexible_event_ids:
            ev = events_by_id.get(ev_id)
            if ev is None:
                continue
            dur = max(15, int((to_utc(ev.end_time) - to_utc(ev.start_time)).total_seconds() // 60))
            t_score = (
                priority_scores[ev.task_id].total_score
                if ev.task_id and ev.task_id in priority_scores
                else 35.0
            )
            linked_task = tasks_by_id.get(ev.task_id) if ev.task_id else None
            if ev.task_id:
                covered_task_ids.add(ev.task_id)
            units.append(
                _SchedulableUnit(
                    unit_key=f"ev:{ev.id}",
                    target_type="calendar_event",
                    target_id=ev.id,
                    title=ev.title,
                    duration_minutes=dur,
                    priority_score=t_score + 10.0,  # preserve already-scheduled intent
                    due_date=linked_task.due_date if linked_task else None,
                    original_start=to_utc(ev.start_time),
                    original_end=to_utc(ev.end_time),
                    task_id=ev.task_id,
                    prereq_task_ids=prereqs_by_task.get(ev.task_id, []) if ev.task_id else [],
                    is_displaced=True,
                )
            )

        for tid in impact.affected_task_ids:
            if tid in covered_task_ids:
                continue
            task = tasks_by_id.get(tid)
            if task is None or task.status in ("completed", "cancelled"):
                continue
            # Skip tasks that already have a valid future non-displaced event unless overrun/replan target
            if (
                task.scheduled_start is not None
                and to_utc(task.scheduled_start) >= ref_utc
                and detected.target_task_id != task.id
                and detected.event_type not in ("manual_replan", "meeting_cancelled")
            ):
                continue

            dur = task.estimated_duration_minutes or 45
            if detected.event_type == "duration_overrun" and detected.target_task_id == task.id:
                dur = dur + detected.extra_minutes

            score_obj = priority_scores.get(task.id)
            units.append(
                _SchedulableUnit(
                    unit_key=f"task:{task.id}",
                    target_type="task",
                    target_id=task.id,
                    title=task.title,
                    duration_minutes=dur,
                    priority_score=score_obj.total_score if score_obj else 20.0,
                    due_date=task.due_date,
                    original_start=to_utc(task.scheduled_start) if task.scheduled_start else None,
                    original_end=to_utc(task.scheduled_end) if task.scheduled_end else None,
                    task_id=task.id,
                    prereq_task_ids=prereqs_by_task.get(task.id, []),
                )
            )

        ordered_units = self._topological_order(units)

        planned_end_by_task: dict[UUID, datetime] = {}
        priority_sat = 0.0
        deadline_sat = 0.0
        preference_fit = 0.0
        disruption_pen = 0.0
        overload_pen = 0.0

        # 3. Search best slot per unit using weighted scoring
        for unit in ordered_units:
            best_slot: tuple[float, datetime, datetime] | None = None
            duration = timedelta(minutes=unit.duration_minutes)
            ref_local_date = ref_utc.astimezone(zone).date()

            for day_offset in range(horizon_days):
                day_date = ref_local_date + timedelta(days=day_offset)
                # Envelope from 07:00 (or work_start) until 22:00 local time; conflict detector blocks rest
                earliest_local_t = min(work_start_t, time(7, 0))
                day_open = datetime.combine(day_date, earliest_local_t, tzinfo=zone).astimezone(
                    timezone.utc
                )
                day_close = datetime.combine(day_date, time(22, 0), tzinfo=zone).astimezone(
                    timezone.utc
                )
                cursor = max(day_open, ref_utc)
                # Snap cursor up to next 15-min boundary
                rem_min = cursor.minute % 15
                if rem_min != 0 or cursor.second != 0:
                    cursor = (cursor + timedelta(minutes=15 - rem_min)).replace(
                        second=0, microsecond=0
                    )

                while cursor + duration <= day_close:
                    cand_start = cursor
                    cand_end = cand_start + duration

                    # Check occupied + rest buffer around existing blocks
                    buffered_start = cand_start
                    buffered_end = cand_end + timedelta(minutes=buffer_minutes)
                    overlap = self.conflicts.has_overlap(buffered_start, buffered_end, occupied)
                    if overlap is not None:
                        # Advance past conflicting interval (+ buffer)
                        nxt = overlap.end + timedelta(minutes=buffer_minutes)
                        rem = nxt.minute % 15
                        if rem != 0:
                            nxt = nxt + timedelta(minutes=15 - rem)
                        cursor = max(cursor + timedelta(minutes=15), nxt.replace(second=0, microsecond=0))
                        continue

                    dep_err = self.conflicts.violates_dependencies(
                        task_id=unit.task_id,
                        candidate_start=cand_start,
                        dependencies=dependencies,
                        tasks_by_id=tasks_by_id,
                        planned_end_by_task=planned_end_by_task,
                    )
                    if dep_err is not None:
                        cursor += timedelta(minutes=15)
                        continue

                    # Evaluate soft score for this candidate slot
                    local_start = cand_start.astimezone(zone)
                    in_work_hours = work_start_t <= local_start.time() <= work_end_t
                    pref_bonus = 12.0 if in_work_hours else 4.0

                    # Prefer spreading across days rather than overloading one day
                    projected_day_load = day_minutes_used[day_date] + unit.duration_minutes
                    overload_cost = (
                        max(0, projected_day_load - daily_capacity) * 0.45
                    )

                    deadline_bonus = 10.0
                    if unit.due_date is not None:
                        if local_start.date() <= unit.due_date:
                            deadline_bonus = 24.0
                        else:
                            deadline_bonus = -18.0

                    disruption_cost = day_offset * 4.5
                    if unit.original_start is not None:
                        hours_shifted = abs((cand_start - unit.original_start).total_seconds()) / 3600.0
                        disruption_cost += min(hours_shifted * 0.6, 15.0)

                    slot_score = (
                        unit.priority_score
                        + deadline_bonus
                        + pref_bonus
                        - disruption_cost
                        - overload_cost
                    )
                    if best_slot is None or slot_score > best_slot[0]:
                        best_slot = (slot_score, cand_start, cand_end)
                    cursor += timedelta(minutes=30)

            if best_slot is not None:
                slot_score, best_start, best_end = best_slot
                occupied.append(TimeSlot(start=best_start, end=best_end, label=unit.title))
                occupied.sort(key=lambda s: s.start)
                if unit.task_id is not None:
                    planned_end_by_task[unit.task_id] = best_end

                placed_day = best_start.astimezone(zone).date()
                day_minutes_used[placed_day] += unit.duration_minutes

                priority_sat += unit.priority_score
                deadline_sat += 20.0 if (unit.due_date is None or placed_day <= unit.due_date) else -10.0
                preference_fit += 10.0
                if day_minutes_used[placed_day] > daily_capacity:
                    overload_pen += 8.0
                if unit.original_start is not None:
                    disruption_pen += min(
                        abs((best_start - unit.original_start).total_seconds()) / 3600.0, 10.0
                    )

                local_s = best_start.astimezone(zone)
                reason_parts = []
                if unit.is_displaced:
                    reason_parts.append("Moved out of unavailable/conflicting window")
                else:
                    reason_parts.append("Scheduled into open focus capacity")
                if unit.due_date is not None:
                    reason_parts.append(f"respecting due date {unit.due_date}")
                reason_parts.append(f"on {local_s.strftime('%a %H:%M')}")

                changes.append(
                    ProposedChangeSpec(
                        change_type="move" if unit.target_type == "calendar_event" else "create_block",
                        target_type=unit.target_type,
                        target_id=unit.target_id,
                        title=unit.title,
                        reason=" ".join(reason_parts) + ".",
                        original_start=unit.original_start,
                        original_end=unit.original_end,
                        proposed_start=best_start,
                        proposed_end=best_end,
                        commitment_type="flexible",
                        event_type="task_block",
                    )
                )
            else:
                # Could not fit cleanly within horizon without violating constraints/overload
                if unit.target_type == "task":
                    changes.append(
                        ProposedChangeSpec(
                            change_type="defer",
                            target_type="task",
                            target_id=unit.target_id,
                            title=unit.title,
                            reason=f"No non-overloaded slot available within {horizon_days} days; safely deferred without deleting.",
                            original_start=unit.original_start,
                            original_end=unit.original_end,
                        )
                    )

        total_score = round(
            priority_sat + deadline_sat + preference_fit - disruption_pen - overload_pen,
            2,
        )
        breakdown = {
            "priority_satisfaction": round(priority_sat, 2),
            "deadline_satisfaction": round(deadline_sat, 2),
            "preference_fit": round(preference_fit, 2),
            "disruption_penalty": round(disruption_pen, 2),
            "overload_penalty": round(overload_pen, 2),
        }

        summary = (
            f"Generated {len(changes)} proposed schedule adjustment(s) for '{detected.title}'."
        )
        reasoning_lines = [
            detected.reason,
            impact.summary,
        ]
        if impact.fixed_event_conflicts:
            reasoning_lines.extend(impact.fixed_event_conflicts)
        if impact.deadline_risks:
            reasoning_lines.extend(impact.deadline_risks)

        return SchedulePlan(
            summary=summary,
            reasoning=" ".join(reasoning_lines),
            score=total_score,
            score_breakdown=breakdown,
            changes=changes,
        )
