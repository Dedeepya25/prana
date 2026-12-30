"""Emergency, guidance, QR, alerts, and suggestions Pydantic schemas matching spec 04_API.md."""

from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import EmergencyConditionItem, EmergencyMedicationItem


class GuidanceConditionSummary(BaseModel):
    """GET /api/guidance/conditions item."""

    key: str
    display_name: str
    headline: str
    available: bool


class EmergencyProfilePayload(BaseModel):
    """GET / PUT /api/emergency/profile payload (PROVISIONAL)."""

    blood_group: Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "unknown"]
    allergies: list[str] = Field(default_factory=list, max_length=20)
    conditions: list[EmergencyConditionItem] = Field(default_factory=list, max_length=20)
    headline_condition_key: str | None = None
    critical_medications: list[EmergencyMedicationItem] = Field(default_factory=list, max_length=8)
    notes: str = Field(default="", max_length=200)
    notify_on_scan: bool = True
    profile_updated_at: str | None = None


class EmergencyContactIn(BaseModel):
    """POST / PUT /api/emergency/contacts request body (PROVISIONAL)."""

    name: str
    relation: str
    email: EmailStr
    phone: str | None = None
    telegram_chat_id: str | None = None
    position: int = Field(default=1, ge=1, le=2)


class EmergencyContactOut(EmergencyContactIn):
    """Emergency contact response item (PROVISIONAL)."""

    id: str


class QrStatusResponse(BaseModel):
    """GET / POST /api/emergency/qr response."""

    active: bool
    created_at: str
    last_scanned_at: str | None = None
    scan_count: int
    url: str
    qr_png_base64: str


class QrRotateResponse(BaseModel):
    """POST /api/emergency/qr/rotate response."""

    url: str
    qr_png_base64: str


class TestAlertResponse(BaseModel):
    """POST /api/emergency/test-alert response (PROVISIONAL)."""

    alert_event_id: str
    status: str
    contact_count: int


class ScanAlertResponse(BaseModel):
    """POST /api/public/emergency/{token}/scan and retry-alert response."""

    alert_event_id: str
    status: str
    notified_at: str | None = None
    contact_count: int


class EmergencySuggestionItem(BaseModel):
    """GET /api/emergency/suggestions item."""

    id: str
    kind: str
    payload: dict[str, Any]
    reason: str
    created_at: str


class SuggestionActionResponse(BaseModel):
    """POST /api/emergency/suggestions/{id}/approve|dismiss response (PROVISIONAL)."""

    id: str
    status: Literal["approved", "dismissed"]
