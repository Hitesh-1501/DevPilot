from fastapi import APIRouter

from app.api.dependencies import AuthServiceDependency, CurrentUser
from app.schemas.user import UserResponse
from app.schemas.auth import (
    AuthTokenResponse,
    MessageResponse,
    RefreshTokenRequest,
)
from fastapi.responses import RedirectResponse

from app.utils.github_oauth import (
    build_github_authorization_url,
    generate_oauth_state,
)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user",
)
async def get_current_user_profile(
    current_user: CurrentUser,
) -> UserResponse:
    """Return the currently authenticated user."""

    return UserResponse.model_validate(current_user)

@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
    summary="Refresh access token",
)

@router.post(
    "/refresh",
    response_model=AuthTokenResponse,
    summary="Refresh access token",
)
async def refresh_access_token(
    request: RefreshTokenRequest,
    auth_service: AuthServiceDependency,
) -> AuthTokenResponse:

    return await auth_service.refresh_access_token(
        request.refresh_token
    )

@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Logout current session",
)
async def logout(
    request: RefreshTokenRequest,
    auth_service: AuthServiceDependency,
) -> MessageResponse:
    """Revoke the current authentication session."""

    await auth_service.logout(request.refresh_token)

    return MessageResponse(
        message="Successfully logged out."
    )


@router.get(
    "/github",
    summary="Start GitHub OAuth authentication",
)
async def github_login() -> RedirectResponse:
    """Redirect the user to GitHub for authentication."""

    state = generate_oauth_state()

    authorization_url = build_github_authorization_url(
        state=state,
    )

    return RedirectResponse(
        url=authorization_url,
        status_code=302,
    )