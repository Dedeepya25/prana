"""FastAPI dependencies for database sessions, current-user auth, and user_id isolation."""

from collections.abc import Generator
from typing import Annotated, Protocol, TypeVar

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models.user import User
from app.security import decode_access_token

_bearer_scheme = HTTPBearer(auto_error=False)


class UserOwnedModel(Protocol):
    """Protocol for SQLAlchemy models scoped by user_id."""

    id: object
    user_id: object


ModelT = TypeVar("ModelT", bound=UserOwnedModel)


def get_db() -> Generator[Session, None, None]:
    """Yield a synchronous SQLAlchemy session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Authenticate Bearer JWT access token and return the active User."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_access_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user_id = payload["sub"]
    user = db.scalar(select(User).where(User.id == user_id, User.is_active.is_(True)))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def list_owned(db: Session, model: type[ModelT], current_user: User) -> Select[tuple[ModelT]]:
    """Return a SQLAlchemy Select pre-filtered to records owned by current_user."""
    return select(model).where(model.user_id == current_user.id)


def get_owned_or_404(
    db: Session,
    model: type[ModelT],
    resource_id: str,
    current_user: User,
) -> ModelT:
    """Fetch a resource owned by current_user, or raise 404 (never 403)."""
    instance = db.scalar(
        select(model).where(
            model.id == resource_id,
            model.user_id == current_user.id,
        )
    )
    if instance is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not found",
        )
    return instance
