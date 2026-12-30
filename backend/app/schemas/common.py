"""Shared Pydantic schemas used across multiple PRANA routers."""

from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated list response per spec 04_API.md."""

    items: list[T]
    total: int
    page: int
    page_size: int


class StatusResponse(BaseModel):
    """Simple status acknowledgement response (PROVISIONAL)."""

    status: str


class ReminderTimeIn(BaseModel):
    """Client-provided reminder time slot input."""

    anchor: Literal["breakfast", "lunch", "dinner", "bedtime", "custom"]
    relation: Literal["before", "at", "after"]
    offset_minutes: int = Field(ge=0, le=120)
    custom_time: str | None = None
    days_of_week: list[int] | None = None
    enabled: bool = True


class ReminderTimeOut(ReminderTimeIn):
    """Server-generated reminder time slot output with id and resolved_time."""

    id: str
    resolved_time: str


class EmergencyHeadline(BaseModel):
    """Headline condition banner on the public emergency view."""

    key: str
    title: str
    text: str


class EmergencyConditionItem(BaseModel):
    """Patient condition entry with optional guidance key."""

    label: str
    guidance_key: str | None = None


class EmergencyMedicationItem(BaseModel):
    """Critical medication summary for emergency responders."""

    name: str
    dose: str


class EmergencyGuidanceItem(BaseModel):
    """First-aid Do/Don't guidance card."""

    key: str
    display_name: str
    look_for: str
    do: list[str]
    dont: list[str]
    call_108_if: list[str]
    reviewed: bool


class PublicEmergencyContact(BaseModel):
    """Publicly visible emergency contact (no email or Telegram ID)."""

    name: str
    relation: str
    phone: str


class EmergencyNumbers(BaseModel):
    """Local emergency helpline numbers."""

    general: str
    ambulance: str


class PublicEmergencyResponse(BaseModel):
    """Fixed public emergency response model shared by /public/emergency/{token} and /emergency/preview."""

    first_name: str
    surname_initial: str
    age: int
    blood_group: str
    blood_group_note: str
    headline: EmergencyHeadline | None = None
    allergies: list[str]
    conditions: list[EmergencyConditionItem]
    medications: list[EmergencyMedicationItem]
    guidance: list[EmergencyGuidanceItem]
    contacts: list[PublicEmergencyContact]
    notes: str
    emergency_numbers: EmergencyNumbers
    updated_at: str
    entered_by: str
