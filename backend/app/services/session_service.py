from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_refresh_token,
    get_refresh_token_expiration,
)
from app.models.user_session import UserSession
from app.repositories.user_session_repository import UserSessionRepository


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