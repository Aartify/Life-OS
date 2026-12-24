import re
from datetime import datetime
from typing import Literal
from uuid import UUID
from zoneinfo import available_timezones

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_AVAILABLE_TIMEZONES = available_timezones()


def _validate_hhmm(value: str | None) -> str | None:
    if value is None:
        return None
    if not _TIME_RE.match(value):
        raise ValueError("Time must be in 24-hour HH:MM format.")
    return value


class UnavailableWindow(BaseModel):
    day_of_week: Literal[
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
    ]
    start_time: str
    end_time: str
    label: str = Field(default="Unavailable", max_length=80)

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_times(cls, value: str) -> str:
        validated = _validate_hhmm(value)
        assert validated is not None
        return validated


class UserPreferencesRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    timezone: str
    work_start_time: str
    work_end_time: str
    daily_focus_minutes: int
    rest_buffer_minutes: int
    protected_rest_start: str | None
    protected_rest_end: str | None
    week_starts_on: str
    planning_style: str
    unavailable_windows: list[UnavailableWindow]
    updated_at: datetime


class UserPreferencesUpdate(BaseModel):
    timezone: str | None = Field(default=None, max_length=64)
    work_start_time: str | None = None
    work_end_time: str | None = None
    daily_focus_minutes: int | None = Field(default=None, ge=30, le=960)
    rest_buffer_minutes: int | None = Field(default=None, ge=0, le=120)
    protected_rest_start: str | None = None
    protected_rest_end: str | None = None
    week_starts_on: Literal["monday", "sunday"] | None = None
    planning_style: Literal["balanced", "focused", "relaxed"] | None = None
    unavailable_windows: list[UnavailableWindow] | None = None

    @field_validator(
        "work_start_time",
        "work_end_time",
        "protected_rest_start",
        "protected_rest_end",
    )
    @classmethod
    def validate_hhmm_fields(cls, value: str | None) -> str | None:
        return _validate_hhmm(value)

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if cleaned != "UTC" and _AVAILABLE_TIMEZONES and cleaned not in _AVAILABLE_TIMEZONES:
            raise ValueError(f"Unknown IANA timezone: {cleaned}")
        return cleaned


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name cannot be blank.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        if value is None:
            return None
        return str(value).strip().lower()
