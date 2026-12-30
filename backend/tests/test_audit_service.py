"""Focused unit tests for the append-only audit service."""

from datetime import date

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.models import AuditLog, Base, User
from app.services import audit_service


@pytest.fixture()
def db_session() -> Session:
    """Create an isolated in-memory SQLite database session."""
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_record_audit_appends_entry_with_ip_prefix_and_ua(db_session: Session) -> None:
    user = User(
        email="audit.user@example.com",
        password_hash="hashed",
        full_name="Audit User",
        date_of_birth=date(1995, 1, 1),
    )
    db_session.add(user)
    db_session.flush()

    entry = audit_service.record_audit(
        db_session,
        user_id=user.id,
        event_type="login_success",
        actor_type="owner",
        actor_ref=user.id,
        ip_address="203.0.113.42",
        user_agent="Mozilla/5.0   TestBrowser/1.0",
        details={"method": "password"},
        result="success",
    )
    db_session.commit()

    stored = db_session.scalar(select(AuditLog).where(AuditLog.id == entry.id))
    assert stored is not None
    assert stored.user_id == user.id
    assert stored.event_type == "login_success"
    assert stored.actor_type == "owner"
    assert stored.actor_ref == user.id
    assert stored.ip_prefix == "203.0"
    assert stored.user_agent_short == "Mozilla/5.0 TestBrowser/1.0"
    assert stored.details == {"method": "password"}
    assert stored.result == "success"
    assert stored.created_at is not None


def test_extract_ip_prefix_ipv4_and_ipv6() -> None:
    assert audit_service.extract_ip_prefix("192.168.1.55") == "192.168"
    assert audit_service.extract_ip_prefix("2001:db8:85a3::8a2e:370:7334") == "2001:0db8:85a3"
    assert audit_service.extract_ip_prefix(None) == "unknown"
    assert audit_service.extract_ip_prefix("not-an-ip") == "unknown"


def test_record_audit_strips_and_redacts_secrets(db_session: Session) -> None:
    user = User(
        email="secret.user@example.com",
        password_hash="hashed",
        full_name="Secret User",
        date_of_birth=date(1995, 1, 1),
    )
    db_session.add(user)
    db_session.flush()

    entry = audit_service.record_audit(
        db_session,
        user_id=user.id,
        event_type="share_created",
        actor_type="owner",
        details={
            "label": "Doctor Visit",
            "password": "my-secret-password",
            "access_token": "eyJhbGciOiJIUzI1NiJ9.abc.def",
            "refresh_token": "raw-refresh",
            "cookie": "refresh_token=xyz",
            "p256dh": "key1",
            "auth": "key2",
            "endpoint": "https://push.example/123",
            "nested": {
                "token": "should-be-removed",
                "note": "Bearer supersecret.jwt.token",
            },
        },
    )

    assert entry.details == {
        "label": "Doctor Visit",
        "nested": {"note": "Bearer [REDACTED]"},
    }


def test_record_audit_rejects_invalid_enums(db_session: Session) -> None:
    with pytest.raises(ValueError, match="event_type"):
        audit_service.record_audit(
            db_session,
            user_id="u1",
            event_type="unknown_event",
            actor_type="owner",
        )

    with pytest.raises(ValueError, match="actor_type"):
        audit_service.record_audit(
            db_session,
            user_id="u1",
            event_type="login_success",
            actor_type="admin",
        )

    with pytest.raises(ValueError, match="result"):
        audit_service.record_audit(
            db_session,
            user_id="u1",
            event_type="login_success",
            actor_type="owner",
            result="partial",
        )


def test_audit_service_has_no_update_or_delete_functions() -> None:
    public_callables = [
        name for name in dir(audit_service) if not name.startswith("_")
    ]
    for forbidden in ("update", "delete", "remove", "purge", "truncate"):
        assert not any(forbidden in name.lower() for name in public_callables)
