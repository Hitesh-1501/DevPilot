from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status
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

    async def refresh_access_token(
        self,
        refresh_token: str,
    ) -> AuthTokenResponse:
        
        """Create a new access token using a valid refresh token."""

        if not refresh_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token is required.",
            )

        session = await self.session_service.get_session_by_refresh_token(
            refresh_token
        )

        if session is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token.",
            )

        if not self.session_service.is_session_valid(session):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has expired.",
            )

        access_token = create_access_token(str(session.user_id))

        return AuthTokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def logout(
        self,
        refresh_token: str,
    ) -> None:
        """Revoke the session associated with a refresh token."""

        if not refresh_token:
            raise ValueError("Refresh token is required.")

        session = await self.session_service.get_session_by_refresh_token(
            refresh_token
        )

        if session is None:
            raise ValueError("Invalid refresh token.")

        await self.session_service.revoke_session(session)