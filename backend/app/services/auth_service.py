"""Authentication service: registration, Argon2id login, lockout, and refresh-token rotation."""

from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.document import Document
from app.models.emergency import EmergencyContact, EmergencyProfile, QrToken
from app.models.reminder import ReminderPlan
from app.models.user import RefreshToken, User, UserSettings
from app.schemas.auth import LoginRequest, MeResponse, OnboardingStatus, RegisterRequest
from app.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_dummy_password,
    verify_password,
)
from app.services.audit_service import record_audit


def _ensure_utc(dt: datetime) -> datetime:
    """Normalize naive datetimes (e.g., from SQLite) to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt


def register_user(db: Session, payload: RegisterRequest) -> User:
    """Register a new patient account and its 1:1 user_settings row."""
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        date_of_birth=payload.date_of_birth,
        phone=payload.phone,
    )
    db.add(user)
    db.flush()

    db.add(UserSettings(user_id=user.id))
    db.commit()
    db.refresh(user)
    return user


def login_user(
    db: Session,
    payload: LoginRequest,
    request: Request,
) -> tuple[str, int, str, User]:
    """Authenticate credentials, enforce lockout, issue access + refresh tokens, and audit."""
    settings = get_settings()
    now = datetime.now(UTC)
    user = db.scalar(select(User).where(User.email == payload.email))

    if user is None or not user.is_active:
        verify_dummy_password(payload.password)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if user.locked_until is not None and _ensure_utc(user.locked_until) > now:
        record_audit(
            db,
            user_id=user.id,
            event_type="login_failed",
            actor_type="owner",
            actor_ref=user.id,
            request=request,
            details={"reason": "locked"},
            result="denied",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not verify_password(payload.password, user.password_hash):
        user.failed_logins += 1
        if user.failed_logins >= 5:
            user.locked_until = now + timedelta(minutes=15)
        record_audit(
            db,
            user_id=user.id,
            event_type="login_failed",
            actor_type="owner",
            actor_ref=user.id,
            request=request,
            details={"failed_logins": user.failed_logins},
            result="denied",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    user.failed_logins = 0
    user.locked_until = None
    user.last_login_at = now

    access_token, expires_in = create_access_token(user.id)
    raw_refresh = generate_opaque_token()
    user_agent = request.headers.get("user-agent")
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            user_agent=user_agent[:512] if user_agent else None,
        )
    )
    record_audit(
        db,
        user_id=user.id,
        event_type="login_success",
        actor_type="owner",
        actor_ref=user.id,
        request=request,
        result="success",
    )
    db.commit()
    return access_token, expires_in, raw_refresh, user


def _revoke_user_refresh_family(db: Session, user_id: str) -> None:
    """Revoke all active refresh tokens for user_id and commit immediately."""
    db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked.is_(False),
        )
        .values(revoked=True)
    )
    db.commit()


def refresh_session(
    db: Session,
    raw_refresh_token: str | None,
    request: Request,
) -> tuple[str, int, str]:
    """Atomically rotate refresh token; revoke family and commit before 401 on reuse."""
    if not raw_refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    token_row = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_refresh_token))
    )
    if token_row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    if token_row.revoked:
        _revoke_user_refresh_family(db, token_row.user_id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    now = datetime.now(UTC)
    if _ensure_utc(token_row.expires_at) <= now:
        token_row.revoked = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    user = db.scalar(
        select(User).where(User.id == token_row.user_id, User.is_active.is_(True))
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    # Atomically consume the old token so concurrent requests cannot both rotate it.
    consume_result = db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.id == token_row.id,
            RefreshToken.revoked.is_(False),
        )
        .values(revoked=True)
    )
    if consume_result.rowcount != 1:
        _revoke_user_refresh_family(db, token_row.user_id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    settings = get_settings()
    new_raw_refresh = generate_opaque_token()
    user_agent = request.headers.get("user-agent")
    new_token_row = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(new_raw_refresh),
        expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        user_agent=user_agent[:512] if user_agent else None,
    )
    db.add(new_token_row)
    db.flush()

    db.execute(
        update(RefreshToken)
        .where(RefreshToken.id == token_row.id)
        .values(replaced_by_id=new_token_row.id)
    )

    access_token, expires_in = create_access_token(user.id)
    db.commit()
    return access_token, expires_in, new_raw_refresh


def logout_user(
    db: Session,
    raw_refresh_token: str | None,
    request: Request,
) -> None:
    """Revoke the current refresh token if present and record a logout audit event."""
    if not raw_refresh_token:
        return

    token_row = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw_refresh_token))
    )
    if token_row is None:
        return

    token_row.revoked = True
    record_audit(
        db,
        user_id=token_row.user_id,
        event_type="logout",
        actor_type="owner",
        actor_ref=token_row.user_id,
        request=request,
        result="success",
    )
    db.commit()


def get_me_payload(db: Session, user: User) -> MeResponse:
    """Build GET /api/me payload with computed age and onboarding flags."""
    today = datetime.now(UTC).date()
    dob = user.date_of_birth
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))

    has_document = db.scalar(select(Document.id).where(Document.user_id == user.id).limit(1)) is not None
    has_profile = (
        db.scalar(select(EmergencyProfile.id).where(EmergencyProfile.user_id == user.id).limit(1))
        is not None
    )
    has_contact = (
        db.scalar(select(EmergencyContact.id).where(EmergencyContact.user_id == user.id).limit(1))
        is not None
    )
    has_qr = (
        db.scalar(
            select(QrToken.id).where(QrToken.user_id == user.id, QrToken.is_active.is_(True)).limit(1)
        )
        is not None
    )
    has_reminders = (
        db.scalar(
            select(ReminderPlan.id)
            .where(ReminderPlan.user_id == user.id, ReminderPlan.active.is_(True))
            .limit(1)
        )
        is not None
    )

    return MeResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        date_of_birth=user.date_of_birth,
        age=age,
        phone=user.phone,
        onboarding=OnboardingStatus(
            document=has_document,
            profile=has_profile,
            contact=has_contact,
            qr=has_qr,
            reminders=has_reminders,
        ),
    )
