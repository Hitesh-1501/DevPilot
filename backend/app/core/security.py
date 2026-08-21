from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

import secrets
from app.core.config import settings


def create_access_token(user_id: str) -> str:
    """Create a signed JWT access token for a user."""

    now = datetime.now(timezone.utc)

    expires_at = now + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload: dict[str, Any] = {
        "sub": user_id,
        "type": "access",
        "iat": now,
        "exp": expires_at,
    }

    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode a JWT and validate its signature and expiration."""

    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )


def get_user_id_from_token(token: str) -> str:
    """
    Validate an access token and return the authenticated user ID.
    """

    payload = decode_access_token(token)

    if payload.get("type") != "access":
        raise ValueError("Invalid access token type.")

    user_id = payload.get("sub")

    if not isinstance(user_id, str) or not user_id:
        raise ValueError("Access token does not contain a valid user ID.")

    return user_id


def create_refresh_token() -> str:
    """
    Create a cryptographically secure opaque refresh token.
    """

    return secrets.token_urlsafe(64)


def get_refresh_token_expiration() -> datetime:
    """
    Return the expiration timestamp for a refresh token.
    """

    return datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )