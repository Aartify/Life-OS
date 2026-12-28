from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from app.models.task import CalendarEvent, Task, TaskDependency
from app.models.user import UserPreferences
from app.services.calendar_service import _expand_event_occurrences, to_utc

_DAY_INDEX_TO_NAME = {
    0: "monday",
    1: "tuesday",
    2: "wednesday",
    3: "thursday",
    4: "friday",
    5: "saturday",
    6: "sunday",
}


def _parse_hhmm(value: str) -> time:
    hh, mm = value.split(":")
    return time(int(hh), int(mm))


@dataclass
class TimeSlot:
    start: datetime
    end: datetime
    label: str = ""
    is_fixed: bool = False
    event_id: UUID | None = None


class EngineConflictDetector:
    """Hard-constraint and overload checker for the Adaptive Planning Engine."""

    def get_zone(self, prefs: UserPreferences | None) -> ZoneInfo:
        tz_name = prefs.timezone if prefs and prefs.timezone else "UTC"
        try:
            return ZoneInfo(tz_name)
        except Exception:
            return ZoneInfo("UTC")

    def build_blocked_intervals(
        self,
        *,
        range_start: datetime,
        range_end: datetime,
        events: list[CalendarEvent],
        prefs: UserPreferences | None,
        exclude_event_ids: set[UUID] | None = None,
        extra_blocked: list[TimeSlot] | None = None,
    ) -> list[TimeSlot]:
        blocked: list[TimeSlot] = []
        excluded = exclude_event_ids or set()
        zone = self.get_zone(prefs)

        for ev in events:
            if ev.id in excluded:
                continue
            for occ_start, occ_end, _ in _expand_event_occurrences(ev, range_start, range_end):
                blocked.append(
                    TimeSlot(
                        start=occ_start,
                        end=occ_end,
                        label=ev.title,
                        is_fixed=(ev.commitment_type == "fixed"),
                        event_id=ev.id,
                    )
                )

        if prefs is not None:
            local_start = range_start.astimezone(zone).date() - timedelta(days=1)
            local_end = range_end.astimezone(zone).date() + timedelta(days=1)
            cur = local_start
            while cur <= local_end:
                day_name = _DAY_INDEX_TO_NAME[cur.weekday()]
                for win in prefs.unavailable_windows or []:
                    if win.get("day_of_week") != day_name:
                        continue
                    ws = datetime.combine(cur, _parse_hhmm(win["start_time"]), tzinfo=zone).astimezone(
                        timezone.utc
                    )
                    we = datetime.combine(cur, _parse_hhmm(win["end_time"]), tzinfo=zone).astimezone(
                        timezone.utc
                    )
                    if we <= ws:
                        we += timedelta(days=1)
                    blocked.append(
                        TimeSlot(
                            start=ws,
                            end=we,
                            label=win.get("label", "Unavailable"),
                            is_fixed=True,
                        )
                    )

                if prefs.protected_rest_start and prefs.protected_rest_end:
                    rs_t = _parse_hhmm(prefs.protected_rest_start)
                    re_t = _parse_hhmm(prefs.protected_rest_end)
                    if re_t <= rs_t:
                        rs = datetime.combine(cur, rs_t, tzinfo=zone).astimezone(timezone.utc)
                        re = datetime.combine(cur + timedelta(days=1), re_t, tzinfo=zone).astimezone(
                            timezone.utc
                        )
                    else:
                        rs = datetime.combine(cur, rs_t, tzinfo=zone).astimezone(timezone.utc)
                        re = datetime.combine(cur, re_t, tzinfo=zone).astimezone(timezone.utc)
                    blocked.append(
                        TimeSlot(start=rs, end=re, label="Protected rest", is_fixed=True)
                    )
                cur += timedelta(days=1)

        if extra_blocked:
            blocked.extend(extra_blocked)

        blocked.sort(key=lambda slot: slot.start)
        return blocked

    def has_overlap(
        self,
        candidate_start: datetime,
        candidate_end: datetime,
        occupied: list[TimeSlot],
    ) -> TimeSlot | None:
        for slot in occupied:
            if slot.start < candidate_end and slot.end > candidate_start:
                return slot
        return None

    def violates_dependencies(
        self,
        *,
        task_id: UUID | None,
        candidate_start: datetime,
        dependencies: list[TaskDependency],
        tasks_by_id: dict[UUID, Task],
        planned_end_by_task: dict[UUID, datetime],
    ) -> str | None:
        if task_id is None:
            return None
        for dep in dependencies:
            if dep.task_id != task_id:
                continue
            prereq = tasks_by_id.get(dep.depends_on_task_id)
            if prereq is None or prereq.status == "completed":
                continue
            prereq_end = planned_end_by_task.get(prereq.id) or (
                to_utc(prereq.scheduled_end) if prereq.scheduled_end else None
            )
            if prereq_end is not None and prereq_end > candidate_start:
                return f"Prerequisite '{prereq.title}' finishes at {prereq_end.isoformat()}."
        return None
