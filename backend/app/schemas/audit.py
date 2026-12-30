"""Audit history Pydantic schemas matching spec 04_API.md."""

from typing import Any

from pydantic import BaseModel


class AuditLogItem(BaseModel):
    """GET /api/audit item."""

    id: str
    created_at: str
    event_type: str
    actor_type: str
    actor_label: str
    details: dict[str, Any]
    ip_prefix: str
    result: str
