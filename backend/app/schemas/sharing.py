"""Doctor sharing Pydantic schemas matching spec 04_API.md."""

from typing import Literal

from pydantic import BaseModel

from app.schemas.records_labs import LabSeriesPoint, RecordItem


class ShareCreateRequest(BaseModel):
    """POST /api/shares request body."""

    label: str
    record_ids: list[str]
    expires_in_hours: Literal[24, 168, 720]


class ShareCreateResponse(BaseModel):
    """POST /api/shares response."""

    id: str
    url: str


class ShareListItem(BaseModel):
    """GET /api/shares item."""

    id: str
    label: str
    record_count: int
    created_at: str
    expires_at: str
    view_count: int
    status: str


class PublicShareLabSeries(BaseModel):
    """Lab series inside GET /api/public/share/{token} (PROVISIONAL)."""

    test_key: str
    display_name: str
    unit: str
    ref_low: float | None = None
    ref_high: float | None = None
    points: list[LabSeriesPoint]


class PublicShareResponse(BaseModel):
    """GET /api/public/share/{token} response."""

    first_name: str
    age: int
    expires_at: str
    records: list[RecordItem]
    lab_series: list[PublicShareLabSeries]
