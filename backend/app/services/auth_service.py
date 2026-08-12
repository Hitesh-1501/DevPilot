from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token
from app.schemas.auth import AuthTokenResponse
from app.services.session_service import SessionService


class AuthService:
    """Business logic for DevPilot authentication."""

    def __init__(self, db: AsyncSession) -> None:
        self.session_service = SessionService(db)

    async def create_authentication_tokens(
        self,
        user_id: str,
    ) -> AuthTokenResponse:
        """
        Create an access token and refresh session
        for an authenticated user.
        """

        if not user_id:
            raise ValueError("User ID is required.")

        access_token = create_access_token(user_id)

        session = await self.session_service.create_session(
            user_id=user_id,
        )

        return AuthTokenResponse(
            access_token=access_token,
            refresh_token=session.refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )