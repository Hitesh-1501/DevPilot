import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_refresh_token,
    get_refresh_token_expiration,
)
from app.models.user_session import UserSession
from app.repositories.user_session_repository import UserSessionRepository


# A person can reasonably be signed in on a few devices/browsers at
# once. Beyond this many, the oldest sessions are dropped on the next
# login so the user_sessions table can't grow forever (every login
# used to add a row that was never removed).
MAX_ACTIVE_SESSIONS_PER_USER = 5


def _as_uuid(value: str | uuid.UUID) -> str | uuid.UUID:
    """Best-effort conversion to ``uuid.UUID`` for the cleanup queries.

    Real callers always pass a UUID (or its string form). Anything
    else is handed through untouched rather than raising here, so this
    housekeeping can never be the reason a login fails.
    """

    try:
        return uuid.UUID(str(value))
    except ValueError:
        return value


class SessionService:
    """Business logic for DevPilot user sessions."""

    def __init__(self, db: AsyncSession) -> None:
        self.repository = UserSessionRepository(db)

    async def create_session(
        self,
        user_id: str,
    ) -> UserSession:
        """Create and persist a new user session."""

        if not user_id:
            raise ValueError("User ID is required to create a session.")


        owner_id = _as_uuid(user_id)

        # Housekeeping before adding the new row: drop this user's
        # expired sessions, then make room so that after the insert
        # they have at most MAX_ACTIVE_SESSIONS_PER_USER.
        await self.repository.delete_expired_for_user(
            owner_id,
            datetime.now(timezone.utc),
        )
        await self.repository.delete_oldest_beyond(
            owner_id,
            MAX_ACTIVE_SESSIONS_PER_USER - 1,
        )

        refresh_token = create_refresh_token()
        expires_at = get_refresh_token_expiration()

        return await self.repository.create(
            user_id=user_id,
            refresh_token=refresh_token,
            expires_at=expires_at,
        )
    async def get_session_by_refresh_token(
        self,
        refresh_token: str,
    ) -> UserSession | None:
        """Find a session using its refresh token."""

        return await self.repository.get_by_refresh_token(
            refresh_token
        )

    def is_session_valid(
        self,
        session: UserSession,
    ) -> bool:
        """Return whether a session is still valid."""

        now = datetime.now(timezone.utc)

        return session.expires_at > now

    async def revoke_session(
        self,
        session: UserSession,
    ) -> None:
        """Revoke a user session."""

        await self.repository.delete(session)