"""Home summary and insights Pydantic schemas matching spec 04_API.md."""

from typing import Literal

from pydantic import BaseModel


class HomeCounts(BaseModel):
    """Document and record counts."""

    documents: int
    confirmed_records: int
    needs_review: int


class LabOverview(BaseModel):
    """Lab range summary counts."""

    within_range: int
    out_of_range: int
    tests_with_history: int


class ReadinessSummary(BaseModel):
    """Emergency & medication readiness checklist."""

    profile: bool
    contact: bool
    qr: bool
    medications: bool
    done: int
    total: int


class HomeSummaryResponse(BaseModel):
    """GET /api/home/summary response."""

    counts: HomeCounts
    lab_overview: LabOverview
    readiness: ReadinessSummary
    pending_suggestions: int


class InsightItem(BaseModel):
    """GET /api/insights item."""

    id: str
    severity: Literal["info", "attention"]
    text: str
    link: str
