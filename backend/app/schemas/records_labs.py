"""Timeline records and Lab Trends Pydantic schemas matching spec 04_API.md."""

from typing import Any

from pydantic import BaseModel


class RecordItem(BaseModel):
    """Record item returned by GET /api/records and GET/PUT /api/records/{id} (PROVISIONAL)."""

    id: str
    document_id: str
    record_type: str
    record_date: str | None = None
    doctor_name: str | None = None
    clinic_name: str | None = None
    fields: dict[str, Any]
    confirmed: bool
    edited_by_user: bool
    original_retained: bool


class RecordUpdateRequest(BaseModel):
    """PUT /api/records/{id} request body (PROVISIONAL)."""

    record_date: str | None = None
    doctor_name: str | None = None
    clinic_name: str | None = None
    fields: dict[str, Any]


class LabTestSummary(BaseModel):
    """GET /api/labs/tests item."""

    test_key: str
    display_name: str
    count: int
    latest_value: float | str
    latest_unit: str
    latest_flag: str
    latest_date: str


class LabPointSummary(BaseModel):
    """Latest or previous lab snapshot."""

    value: float | str
    date: str
    flag: str


class LabSeriesPoint(BaseModel):
    """Single point on a lab trend chart."""

    date: str
    value: float
    flag: str
    document_id: str


class LabTrendResponse(BaseModel):
    """GET /api/labs/{test_key} response."""

    display_name: str
    unit: str
    ref_low: float | None = None
    ref_high: float | None = None
    latest: LabPointSummary
    previous: LabPointSummary | None = None
    delta: float | None = None
    points: list[LabSeriesPoint]


class LabReportKeyTest(BaseModel):
    """Key test preview inside a lab report summary."""

    name: str
    value: str
    unit: str


class LabReportSummary(BaseModel):
    """GET /api/labs/reports item."""

    document_id: str
    date: str
    report_name: str
    key_tests: list[LabReportKeyTest]
    status: str
