"""Append-only audit logging service per spec 03_DATA_AND_AUTH.md."""

import ipaddress
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.security import redact_sensitive_text

ALLOWED_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "login_success",
        "login_failed",
        "logout",
        "document_uploaded",
        "document_original_viewed",
        "document_original_deleted",
        "record_confirmed",
        "record_deleted",
        "profile_updated",
        "suggestion_approved",
        "suggestion_dismissed",
        "contact_changed",
        "qr_generated",
        "qr_downloaded",
        "qr_rotated",
        "emergency_viewed",
        "emergency_scan_alert",
        "handwriting_sent",
        "share_created",
        "share_revoked",
        "share_viewed",
        "share_denied",
        "push_enabled",
        "push_disabled",
        "reminder_plan_changed",
    }
)

ALLOWED_ACTOR_TYPES: frozenset[str] = frozenset(
    {"owner", "public_qr", "doctor_link", "system"}
)

ALLOWED_RESULTS: frozenset[str] = frozenset({"success", "denied", "error"})

_SENSITIVE_DETAIL_KEYS: frozenset[str] = frozenset(
    {
        "password",
        "password_hash",
        "token",
        "access_token",
        "refresh_token",
        "token_hash",
        "token_encrypted",
        "cookie",
        "cookies",
        "set_cookie",
        "authorization",
        "secret",
        "jwt",
        "api_key",
        "p256dh",
        "auth",
        "endpoint",
    }
)


def extract_ip_prefix(ip_str: str | None) -> str:
    """Return IPv4 first 2 octets or IPv6 first 3 hextets; 'unknown' if invalid."""
    if not ip_str:
        return "unknown"
    try:
        addr = ipaddress.ip_address(ip_str.strip())
    except ValueError:
        return "unknown"

    if isinstance(addr, ipaddress.IPv4Address):
        parts = addr.exploded.split(".")
        return f"{parts[0]}.{parts[1]}"

    hextets = addr.exploded.split(":")
    return ":".join(hextets[:3])


def shorten_user_agent(user_agent: str | None, max_length: int = 120) -> str:
    """Return a sanitized, bounded user-agent string."""
    if not user_agent:
        return "unknown"
    cleaned = " ".join(user_agent.split())
    cleaned = redact_sensitive_text(cleaned)
    return cleaned[:max_length] if cleaned else "unknown"


def sanitize_audit_details(details: dict[str, Any] | None) -> dict[str, Any]:
    """Remove secret keys and redact sensitive string values from audit metadata."""
    if details is None:
        return {}
    if not isinstance(details, dict):
        raise TypeError("Audit details must be a dictionary")

    sanitized: dict[str, Any] = {}
    for key, value in details.items():
        key_str = str(key)
        if key_str.lower() in _SENSITIVE_DETAIL_KEYS:
            continue
        sanitized[key_str] = _sanitize_value(value)
    return sanitized


def _sanitize_value(value: Any) -> Any:
    """Recursively sanitize nested dicts, lists, and strings for audit metadata."""
    if isinstance(value, dict):
        return sanitize_audit_details(value)
    if isinstance(value, list):
        return [_sanitize_value(item) for item in value]
    if isinstance(value, str):
        return redact_sensitive_text(value)
    return value


def record_audit(
    db: Session,
    *,
    user_id: str,
    event_type: str,
    actor_type: str,
    actor_ref: str | None = None,
    request: Request | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    details: dict[str, Any] | None = None,
    result: str = "success",
) -> AuditLog:
    """Append an immutable AuditLog entry to the active database session."""
    if event_type not in ALLOWED_EVENT_TYPES:
        raise ValueError(f"Unsupported audit event_type: {event_type}")
    if actor_type not in ALLOWED_ACTOR_TYPES:
        raise ValueError(f"Unsupported audit actor_type: {actor_type}")
    if result not in ALLOWED_RESULTS:
        raise ValueError(f"Unsupported audit result: {result}")

    resolved_ip = ip_address
    resolved_ua = user_agent
    if request is not None:
        if resolved_ip is None and request.client:
            resolved_ip = request.client.host
        if resolved_ua is None:
            resolved_ua = request.headers.get("user-agent")

    entry = AuditLog(
        user_id=user_id,
        event_type=event_type,
        actor_type=actor_type,
        actor_ref=actor_ref,
        ip_prefix=extract_ip_prefix(resolved_ip),
        user_agent_short=shorten_user_agent(resolved_ua),
        details=sanitize_audit_details(details),
        result=result,
    )
    db.add(entry)
    db.flush()
    return entry
