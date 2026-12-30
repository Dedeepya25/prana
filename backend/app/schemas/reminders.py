"""Reminders Pydantic schemas matching spec 04_API.md."""

from typing import Literal

from pydantic import BaseModel

from app.schemas.common import ReminderTimeIn, ReminderTimeOut


class ReminderPlanIn(BaseModel):
    """Client-provided reminder plan input."""

    record_id: str | None = None
    drug_name: str
    dose_text: str
    start_date: str
    end_date: str | None = None
    as_needed: bool = False
    times: list[ReminderTimeIn]


class ReminderPlanOut(BaseModel):
    """Server-returned reminder plan with generated ids and resolved times (PROVISIONAL)."""

    id: str
    record_id: str | None = None
    drug_name: str
    dose_text: str
    start_date: str
    end_date: str | None = None
    as_needed: bool
    active: bool
    source: str
    times: list[ReminderTimeOut]


class TodayDoseItem(BaseModel):
    """Scheduled dose item for GET /api/reminders/today."""

    dose_id: str
    plan_id: str
    drug_name: str
    dose_text: str
    label: str
    scheduled_for: str
    status: str
    snoozed_until: str | None = None


class AsNeededItem(BaseModel):
    """As-needed medication item for GET /api/reminders/today."""

    plan_id: str
    drug_name: str
    dose_text: str


class RemindersTodayResponse(BaseModel):
    """GET /api/reminders/today response."""

    doses: list[TodayDoseItem]
    as_needed: list[AsNeededItem]


class DoseActionRequest(BaseModel):
    """POST /api/reminders/doses/{id}/action request body."""

    action: Literal["taken", "snooze", "skip"]


class DoseActionResponse(BaseModel):
    """POST /api/reminders/doses/{id}/action response (PROVISIONAL)."""

    dose_id: str
    status: str
    snoozed_until: str | None = None


class AdherenceResponse(BaseModel):
    """GET /api/reminders/adherence response."""

    taken: int
    due: int
    days: int
