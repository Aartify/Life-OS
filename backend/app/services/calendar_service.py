from calendar import monthrange
from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.task import CalendarEvent
from app.models.user import UserPreferences
from app.repositories.life_repository import LifeRepository
from app.repositories.task_calendar_repository import TaskCalendarRepository
from app.repositories.user_repository import UserRepository
from app.schemas.task import (
    CalendarEventCreate,
    CalendarEventRead,
    CalendarEventUpdate,
    ConflictCheckRequest,
    ConflictCheckResponse,
    ConflictItem,
)

_DAY_INDEX_TO_NAME = {
    0: "monday",
    1: "tuesday",
    2: "wednesday",
    3: "thursday",
    4: "friday",
    5: "saturday",
    6: "sunday",
}


def to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _parse_hhmm(value: str) -> time:
    hh, mm = value.split(":")
    return time(int(hh), int(mm))


def _add_months(d: date, months: int) -> date:
    total_months = d.month - 1 + months
    year = d.year + total_months // 12
    month = total_months % 12 + 1
    day = min(d.day, monthrange(year, month)[1])
    return date(year, month, day)


def _expand_event_occurrences(
    event: CalendarEvent,
    range_start: datetime,
    range_end: datetime,
) -> list[tuple[datetime, datetime, bool]]:
    """Expand a base event (and optional recurrence) into (start, end, is_occurrence) tuples."""
    base_start = to_utc(event.start_time)
    base_end = to_utc(event.end_time)
    duration = base_end - base_start
    rule = event.recurrence_rule or "none"

    if rule == "none":
        if base_start < range_end and base_end > range_start:
            return [(base_start, base_end, False)]
        return []

    occurrences: list[tuple[datetime, datetime, bool]] = []
    max_end = to_utc(range_end)
    if event.recurrence_end_date is not None:
        rec_limit = datetime.combine(
            event.recurrence_end_date + timedelta(days=1),
            time.min,
            tzinfo=timezone.utc,
        )
        if rec_limit < max_end:
            max_end = rec_limit

    step_index = 0
    # Guard against runaway iteration
    while step_index < 400:
        if rule == "daily":
            occ_start = base_start + timedelta(days=step_index)
        elif rule == "weekdays":
            occ_start = base_start + timedelta(days=step_index)
            if occ_start.weekday() >= 5:
                step_index += 1
                continue
        elif rule == "weekly":
            occ_start = base_start + timedelta(weeks=step_index)
        elif rule == "monthly":
            next_date = _add_months(base_start.date(), step_index)
            occ_start = datetime.combine(next_date, base_start.timetz())
        else:
            break

        occ_end = occ_start + duration
        if occ_start >= max_end:
            break
        if occ_end > range_start and occ_start < range_end:
            occurrences.append((occ_start, occ_end, step_index > 0))
        step_index += 1

    return occurrences


class CalendarService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = TaskCalendarRepository(db)
        self.life_repo = LifeRepository(db)
        self.user_repo = UserRepository(db)

    def _get_zone(self, prefs: UserPreferences | None) -> ZoneInfo:
        tz_name = prefs.timezone if prefs and prefs.timezone else "UTC"
        try:
            return ZoneInfo(tz_name)
        except Exception:
            return ZoneInfo("UTC")

    def _check_preferences_conflicts(
        self,
        prefs: UserPreferences | None,
        start_utc: datetime,
        end_utc: datetime,
    ) -> list[ConflictItem]:
        if prefs is None:
            return []

        conflicts: list[ConflictItem] = []
        zone = self._get_zone(prefs)
        local_start = start_utc.astimezone(zone)
        local_end = end_utc.astimezone(zone)

        # Check each local date covered by [local_start, local_end)
        cursor_date = local_start.date()
        end_date = local_end.date()
        while cursor_date <= end_date:
            day_name = _DAY_INDEX_TO_NAME[cursor_date.weekday()]
            for window in prefs.unavailable_windows or []:
                if window.get("day_of_week") != day_name:
                    continue
                w_start = datetime.combine(cursor_date, _parse_hhmm(window["start_time"]), tzinfo=zone)
                w_end = datetime.combine(cursor_date, _parse_hhmm(window["end_time"]), tzinfo=zone)
                if w_end <= w_start:
                    w_end += timedelta(days=1)
                if local_start < w_end and local_end > w_start:
                    conflicts.append(
                        ConflictItem(
                            kind="unavailable_window",
                            severity="warning",
                            message=f"Overlaps unavailable window '{window.get('label', 'Unavailable')}' ({window['start_time']}–{window['end_time']}).",
                        )
                    )

            if prefs.protected_rest_start and prefs.protected_rest_end:
                r_start_t = _parse_hhmm(prefs.protected_rest_start)
                r_end_t = _parse_hhmm(prefs.protected_rest_end)
                if r_end_t <= r_start_t:
                    # Overnight rest window: check previous evening->morning and tonight->tomorrow
                    spans = [
                        (
                            datetime.combine(cursor_date - timedelta(days=1), r_start_t, tzinfo=zone),
                            datetime.combine(cursor_date, r_end_t, tzinfo=zone),
                        ),
                        (
                            datetime.combine(cursor_date, r_start_t, tzinfo=zone),
                            datetime.combine(cursor_date + timedelta(days=1), r_end_t, tzinfo=zone),
                        ),
                    ]
                else:
                    spans = [
                        (
                            datetime.combine(cursor_date, r_start_t, tzinfo=zone),
                            datetime.combine(cursor_date, r_end_t, tzinfo=zone),
                        )
                    ]
                for rs, re in spans:
                    if local_start < re and local_end > rs:
                        conflicts.append(
                            ConflictItem(
                                kind="protected_rest",
                                severity="warning",
                                message=f"Overlaps protected rest hours ({prefs.protected_rest_start}–{prefs.protected_rest_end}).",
                            )
                        )
                        break

            cursor_date += timedelta(days=1)

        return conflicts

    def check_conflicts(
        self,
        user_id: UUID,
        payload: ConflictCheckRequest,
    ) -> ConflictCheckResponse:
        start_utc = to_utc(payload.start_time)
        end_utc = to_utc(payload.end_time)
        conflicts: list[ConflictItem] = []

        events = self.repo.list_events_for_range(user_id, end_utc)
        for ev in events:
            if payload.exclude_event_id is not None and ev.id == payload.exclude_event_id:
                continue
            for occ_start, occ_end, _ in _expand_event_occurrences(ev, start_utc, end_utc):
                if occ_start < end_utc and occ_end > start_utc:
                    conflicts.append(
                        ConflictItem(
                            kind="event_overlap",
                            severity="error" if ev.commitment_type == "fixed" else "warning",
                            message=f"Overlaps '{ev.title}' ({ev.commitment_type}).",
                            conflicting_event_id=ev.id,
                        )
                    )
                    break

        prefs = self.user_repo.get_preferences(user_id)
        conflicts.extend(self._check_preferences_conflicts(prefs, start_utc, end_utc))

        if payload.task_id is not None:
            deps = [d for d in self.repo.list_dependencies(user_id) if d.task_id == payload.task_id]
            for dep in deps:
                prereq = self.repo.get_task(user_id, dep.depends_on_task_id)
                if prereq and prereq.status != "completed" and prereq.scheduled_end:
                    if to_utc(prereq.scheduled_end) > start_utc:
                        conflicts.append(
                            ConflictItem(
                                kind="dependency_order",
                                severity="error",
                                message=f"Depends on '{prereq.title}', which finishes later.",
                            )
                        )

        return ConflictCheckResponse(has_conflicts=len(conflicts) > 0, conflicts=conflicts)

    def list_events(
        self,
        user_id: UUID,
        *,
        range_start: datetime,
        range_end: datetime,
    ) -> list[CalendarEventRead]:
        start_utc = to_utc(range_start)
        end_utc = to_utc(range_end)
        events = self.repo.list_events_for_range(user_id, end_utc)
        prefs = self.user_repo.get_preferences(user_id)

        expanded: list[CalendarEventRead] = []
        for ev in events:
            for occ_start, occ_end, is_occ in _expand_event_occurrences(ev, start_utc, end_utc):
                item = CalendarEventRead.model_validate(ev)
                item.source_event_id = ev.id
                item.is_occurrence = is_occ
                item.start_time = occ_start
                item.end_time = occ_end
                expanded.append(item)

        expanded.sort(key=lambda item: item.start_time)

        # Annotate overlap & preference conflicts across the visible range
        for idx, item in enumerate(expanded):
            item_conflicts: list[ConflictItem] = []
            for other_idx, other in enumerate(expanded):
                if idx == other_idx:
                    continue
                if other.start_time < item.end_time and other.end_time > item.start_time:
                    item_conflicts.append(
                        ConflictItem(
                            kind="event_overlap",
                            severity="error" if other.commitment_type == "fixed" else "warning",
                            message=f"Overlaps '{other.title}'.",
                            conflicting_event_id=other.source_event_id,
                        )
                    )
            if item.event_type != "rest" and item.event_type != "unavailable":
                item_conflicts.extend(
                    self._check_preferences_conflicts(prefs, item.start_time, item.end_time)
                )
            item.conflicts = item_conflicts

        return expanded

    def get_event_or_404(self, user_id: UUID, event_id: UUID) -> CalendarEvent:
        ev = self.repo.get_event(user_id, event_id)
        if ev is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Calendar event not found.",
            )
        return ev

    def create_event(self, user_id: UUID, payload: CalendarEventCreate) -> CalendarEventRead:
        if payload.life_area_id is not None:
            if self.life_repo.get_life_area(user_id, payload.life_area_id) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Life area not found.")

        task = None
        if payload.task_id is not None:
            task = self.repo.get_task(user_id, payload.task_id)
            if task is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")

        start_utc = to_utc(payload.start_time)
        end_utc = to_utc(payload.end_time)

        data = payload.model_dump()
        data["start_time"] = start_utc
        data["end_time"] = end_utc
        event = self.repo.create_event(user_id, **data)

        if task is not None:
            self.repo.update_task(
                task,
                scheduled_start=start_utc,
                scheduled_end=end_utc,
            )

        conflict_res = self.check_conflicts(
            user_id,
            ConflictCheckRequest(
                start_time=start_utc,
                end_time=end_utc,
                exclude_event_id=event.id,
                task_id=payload.task_id,
            ),
        )
        read = CalendarEventRead.model_validate(event)
        read.source_event_id = event.id
        read.conflicts = conflict_res.conflicts
        return read

    def update_event(
        self,
        user_id: UUID,
        event_id: UUID,
        payload: CalendarEventUpdate,
    ) -> CalendarEventRead:
        event = self.get_event_or_404(user_id, event_id)
        updates = payload.model_dump(exclude_unset=True, exclude={"confirm_fixed_move"})

        moving_time = False
        if "start_time" in updates and to_utc(updates["start_time"]) != to_utc(event.start_time):
            moving_time = True
        if "end_time" in updates and to_utc(updates["end_time"]) != to_utc(event.end_time):
            moving_time = True

        if event.commitment_type == "fixed" and moving_time and not payload.confirm_fixed_move:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Fixed commitments cannot be moved without explicit confirmation.",
            )

        if "start_time" in updates:
            updates["start_time"] = to_utc(updates["start_time"])
        if "end_time" in updates:
            updates["end_time"] = to_utc(updates["end_time"])

        eff_start = to_utc(updates.get("start_time", event.start_time))
        eff_end = to_utc(updates.get("end_time", event.end_time))
        if eff_end <= eff_start:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="end_time must be after start_time.",
            )

        if updates.get("life_area_id") is not None:
            if self.life_repo.get_life_area(user_id, updates["life_area_id"]) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Life area not found.")

        updated = self.repo.update_event(event, **updates) if updates else event

        if updated.task_id is not None and moving_time:
            task = self.repo.get_task(user_id, updated.task_id)
            if task is not None:
                self.repo.update_task(
                    task,
                    scheduled_start=to_utc(updated.start_time),
                    scheduled_end=to_utc(updated.end_time),
                )

        conflict_res = self.check_conflicts(
            user_id,
            ConflictCheckRequest(
                start_time=to_utc(updated.start_time),
                end_time=to_utc(updated.end_time),
                exclude_event_id=updated.id,
                task_id=updated.task_id,
            ),
        )
        read = CalendarEventRead.model_validate(updated)
        read.source_event_id = updated.id
        read.conflicts = conflict_res.conflicts
        return read

    def delete_event(self, user_id: UUID, event_id: UUID) -> None:
        event = self.get_event_or_404(user_id, event_id)
        self.repo.delete_event(event)
