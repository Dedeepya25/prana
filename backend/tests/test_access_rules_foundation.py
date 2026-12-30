"""Tests for Access Rules 1, 2, 13, and 14 from spec/03_DATA_AND_AUTH.md."""

import uuid
from collections.abc import Generator
from datetime import UTC, date, datetime, timedelta
from typing import Annotated

import jwt
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.deps import get_current_user, get_db, get_owned_or_404
from app.models import (
    AuditLog,
    Document,
    EmergencySuggestion,
    Record,
    RefreshToken,
    ReminderPlan,
    ShareLink,
    User,
)
from app.routers.auth import router as auth_router
from app.security import rate_limiter


def _register_and_login(
    client: TestClient,
    *,
    email: str,
    full_name: str,
    password: str = "ValidPass123!",
) -> tuple[str, str, str]:
    """Register a user and log in, returning (user_id, access_token, refresh_token)."""
    rate_limiter.reset()
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": password,
            "date_of_birth": "1994-06-15",
            "accepted_prototype_notice": True,
        },
    )
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]

    rate_limiter.reset()
    login = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    access_token = login.json()["access_token"]
    refresh_token = login.cookies.get("refresh_token")
    assert refresh_token is not None
    return user_id, access_token, refresh_token


@pytest.fixture()
def ownership_client(
    isolated_db: sessionmaker[Session],
) -> Generator[tuple[TestClient, sessionmaker[Session]], None, None]:
    """Test-only FastAPI app exposing get_owned_or_404 across all Rule 1 models."""
    test_app = FastAPI()
    test_app.include_router(auth_router, prefix="/api")

    model_map = {
        "document": Document,
        "record": Record,
        "plan": ReminderPlan,
        "share": ShareLink,
        "suggestion": EmergencySuggestion,
    }

    @test_app.get("/api/_test/owned/{kind}/{resource_id}")
    def read_owned_resource(
        kind: str,
        resource_id: str,
        current_user: Annotated[User, Depends(get_current_user)],
        db: Annotated[Session, Depends(get_db)],
    ) -> dict[str, str]:
        model = model_map[kind]
        obj = get_owned_or_404(db, model, resource_id, current_user)
        return {"id": obj.id}

    def override_get_db() -> Generator[Session, None, None]:
        db = isolated_db()
        try:
            yield db
        finally:
            db.close()

    test_app.dependency_overrides[get_db] = override_get_db
    rate_limiter.reset()

    with TestClient(test_app) as client:
        yield client, isolated_db

    test_app.dependency_overrides.clear()
    rate_limiter.reset()


def test_rule_1_ownership_isolation_returns_404_for_foreign_resources(
    ownership_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    """Rule 1: Owner A requesting Owner B's document/record/plan/share/suggestion gets 404."""
    client, SessionMaker = ownership_client

    _, token_a, _ = _register_and_login(
        client, email="owner.a@example.com", full_name="Owner A"
    )
    owner_b_id, token_b, _ = _register_and_login(
        client, email="owner.b@example.com", full_name="Owner B"
    )

    now = datetime.now(UTC)
    with SessionMaker() as db:
        doc_b = Document(
            user_id=owner_b_id,
            doc_type="prescription",
            original_filename="rx.png",
            stored_path="stored-uuid-bin",
            mime_type="image/png",
            size_bytes=2048,
            page_count=1,
            sha256="a" * 64,
            status="needs_review",
            ocr_method="tesseract",
            uploaded_at=now,
        )
        db.add(doc_b)
        db.flush()

        rec_b = Record(
            user_id=owner_b_id,
            document_id=doc_b.id,
            record_type="prescription_item",
            fields={"drug_name": "Metformin"},
            field_confidence={"drug_name": 0.95},
            field_boxes={},
            flagged_fields=[],
        )
        db.add(rec_b)
        db.flush()

        plan_b = ReminderPlan(
            user_id=owner_b_id,
            record_id=rec_b.id,
            drug_name="Metformin",
            dose_text="500 mg",
            start_date=date(2026, 1, 1),
            source="prescription",
        )
        db.add(plan_b)

        share_b = ShareLink(
            user_id=owner_b_id,
            token_hash="b" * 64,
            label="Doctor Visit",
            record_ids=[rec_b.id],
            expires_at=now + timedelta(hours=24),
        )
        db.add(share_b)

        suggestion_b = EmergencySuggestion(
            user_id=owner_b_id,
            kind="add_medication",
            payload={"name": "Metformin", "dose": "500 mg"},
            payload_hash="c" * 64,
            source_record_id=rec_b.id,
            status="pending",
        )
        db.add(suggestion_b)
        db.commit()

        resource_ids = {
            "document": doc_b.id,
            "record": rec_b.id,
            "plan": plan_b.id,
            "share": share_b.id,
            "suggestion": suggestion_b.id,
        }

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    for kind, resource_id in resource_ids.items():
        # Owner A must receive 404 (never 403)
        foreign_res = client.get(
            f"/api/_test/owned/{kind}/{resource_id}",
            headers=headers_a,
        )
        assert foreign_res.status_code == 404
        assert foreign_res.status_code != 403
        assert foreign_res.json() == {"detail": "Not found"}

        # Owner B can access their own resource
        own_res = client.get(
            f"/api/_test/owned/{kind}/{resource_id}",
            headers=headers_b,
        )
        assert own_res.status_code == 200
        assert own_res.json() == {"id": resource_id}


def test_rule_2_access_token_validation_on_me(
    api_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    """Rule 2: Owner route with no/expired/invalid/wrong-type access token returns 401."""
    client, _ = api_client
    settings = get_settings()

    user_id, valid_token, _ = _register_and_login(
        client, email="rule2@example.com", full_name="Rule Two"
    )

    # Positive valid-token case
    ok_res = client.get("/api/me", headers={"Authorization": f"Bearer {valid_token}"})
    assert ok_res.status_code == 200
    assert ok_res.json()["email"] == "rule2@example.com"

    # 1. Missing Authorization header
    assert client.get("/api/me").status_code == 401

    # 2. Expired access JWT
    past = datetime.now(UTC) - timedelta(minutes=20)
    expired_token = jwt.encode(
        {
            "sub": user_id,
            "iat": int((past - timedelta(minutes=15)).timestamp()),
            "exp": int(past.timestamp()),
            "jti": str(uuid.uuid4()),
            "type": "access",
        },
        settings.JWT_SECRET,
        algorithm="HS256",
    )
    assert (
        client.get("/api/me", headers={"Authorization": f"Bearer {expired_token}"}).status_code
        == 401
    )

    # 3. Malformed and tampered JWTs
    assert (
        client.get("/api/me", headers={"Authorization": "Bearer not-a-valid-jwt"}).status_code
        == 401
    )
    tampered_token = valid_token[:-1] + ("A" if valid_token[-1] != "A" else "B")
    assert (
        client.get("/api/me", headers={"Authorization": f"Bearer {tampered_token}"}).status_code
        == 401
    )

    # 4. Wrong token type (type="refresh" instead of type="access")
    now = datetime.now(UTC)
    wrong_type_token = jwt.encode(
        {
            "sub": user_id,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=15)).timestamp()),
            "jti": str(uuid.uuid4()),
            "type": "refresh",
        },
        settings.JWT_SECRET,
        algorithm="HS256",
    )
    assert (
        client.get("/api/me", headers={"Authorization": f"Bearer {wrong_type_token}"}).status_code
        == 401
    )


def test_rule_13_account_lockout_on_sixth_failed_login(
    api_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    """Rule 13: 5 failed logins lock account 15 min; 6th attempt (and correct pw) return generic 401."""
    client, SessionMaker = api_client
    correct_password = "CorrectPassword123!"

    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Lockout User",
            "email": "lockout@example.com",
            "password": correct_password,
            "date_of_birth": "1990-01-01",
            "accepted_prototype_notice": True,
        },
    )
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]

    # Attempts 1 through 5: wrong password, resetting IP limiter between attempts
    for _ in range(5):
        rate_limiter.reset()
        res = client.post(
            "/api/auth/login",
            json={"email": "lockout@example.com", "password": "WrongPassword123!"},
        )
        assert res.status_code == 401
        assert res.json() == {"detail": "Invalid email or password"}

    # 6th attempt with wrong password -> locked, same generic 401
    rate_limiter.reset()
    sixth_res = client.post(
        "/api/auth/login",
        json={"email": "lockout@example.com", "password": "WrongPassword123!"},
    )
    assert sixth_res.status_code == 401
    assert sixth_res.json() == {"detail": "Invalid email or password"}

    # Even with the CORRECT password while locked -> still 401 generic error
    rate_limiter.reset()
    correct_while_locked = client.post(
        "/api/auth/login",
        json={"email": "lockout@example.com", "password": correct_password},
    )
    assert correct_while_locked.status_code == 401
    assert correct_while_locked.json() == {"detail": "Invalid email or password"}

    with SessionMaker() as db:
        user = db.scalar(select(User).where(User.id == user_id))
        assert user is not None
        assert user.locked_until is not None
        assert user.failed_logins == 5

        audit_rows = list(
            db.scalars(
                select(AuditLog)
                .where(AuditLog.user_id == user_id, AuditLog.event_type == "login_failed")
                .order_by(AuditLog.created_at)
            )
        )
        assert len(audit_rows) == 7
        assert all(row.result == "denied" for row in audit_rows)
        locked_audits = [row for row in audit_rows if row.details == {"reason": "locked"}]
        assert len(locked_audits) == 2


def test_rule_14_multi_session_refresh_reuse_revokes_entire_family(
    api_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    """Rule 14: Reusing a rotated refresh token revokes all active sessions for that user."""
    client, SessionMaker = api_client
    email = "multisession@example.com"
    password = "ValidPassword123!"

    user_id, _, s1_token_1 = _register_and_login(
        client, email=email, full_name="Multi Session", password=password
    )

    # Second independent login session for the same user
    rate_limiter.reset()
    login_2 = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert login_2.status_code == 200
    s2_token_1 = login_2.cookies.get("refresh_token")
    assert s2_token_1 is not None
    assert s2_token_1 != s1_token_1

    # Rotate Session 1's token: s1_token_1 -> s1_token_2
    client.cookies.set("refresh_token", s1_token_1, path="/api/auth")
    rot_1 = client.post("/api/auth/refresh")
    assert rot_1.status_code == 200
    s1_token_2 = rot_1.cookies.get("refresh_token")
    assert s1_token_2 is not None
    assert s1_token_2 != s1_token_1

    # Reuse Session 1's old token s1_token_1 -> 401 and revokes ALL tokens for user_id
    client.cookies.set("refresh_token", s1_token_1, path="/api/auth")
    reuse_res = client.post("/api/auth/refresh")
    assert reuse_res.status_code == 401

    with SessionMaker() as db:
        active_tokens = list(
            db.scalars(
                select(RefreshToken).where(
                    RefreshToken.user_id == user_id,
                    RefreshToken.revoked.is_(False),
                )
            )
        )
        assert active_tokens == []

    # Neither Session 1's rotated token nor Session 2's token can refresh afterward
    client.cookies.set("refresh_token", s1_token_2, path="/api/auth")
    assert client.post("/api/auth/refresh").status_code == 401

    client.cookies.set("refresh_token", s2_token_1, path="/api/auth")
    assert client.post("/api/auth/refresh").status_code == 401
