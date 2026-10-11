import secrets
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Query, Request

from app.api.dependencies import AuthServiceDependency, CurrentUser
from app.schemas.user import UserResponse
from app.schemas.auth import (
    AuthTokenResponse,
    GitHubOAuthExchangeRequest,
    MessageResponse,
    RefreshTokenRequest,
)
from fastapi.responses import RedirectResponse
from redis.exceptions import RedisError

from app.utils.github_oauth import (
    build_github_authorization_url,
    generate_oauth_state,
)
from app.core.exceptions import AppException, AuthenticationError
from app.services.oauth_state_service import OAuthStateService
from app.services.github_oauth_service import GitHubOAuthService

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db
from app.services.auth_service import AuthService
from app.repositories.project_configuration_repository import (
    ProjectConfigurationRepository,
)
from app.services.github_account_service import GitHubAccountService
from app.services.github_oauth_service import GitHubOAuthService
from app.services.oauth_state_service import OAuthStateService
from app.services.oauth_handoff_service import OAuthHandoffService
from app.core.redis import redis_client
from app.core.config import settings




router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)

OAUTH_BROWSER_COOKIE = "devpilot_oauth_browser"


def _frontend_oauth_redirect(error_code: str) -> RedirectResponse:
    query = urlencode({"error": error_code})
    response = RedirectResponse(
        url=f"{settings.FRONTEND_OAUTH_CALLBACK_URL}?{query}",
        status_code=302,
    )
    response.delete_cookie(
        OAUTH_BROWSER_COOKIE,
        path=f"{settings.API_V1_PREFIX}/auth",
    )
    return response


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user",
)
async def get_current_user_profile(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """Return the currently authenticated user.

    Also reports whether the user has already completed onboarding, so
    the frontend can send returning users straight to the dashboard
    instead of repeating GitHub repository selection and configuration.
    """

    profile = UserResponse.model_validate(current_user)

    profile.onboarding_completed = (
        await ProjectConfigurationRepository(db).exists_for_user(
            current_user.id
        )
    )

    return profile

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
    browser_binding = secrets.token_urlsafe(32)

    state_service = OAuthStateService(redis_client)

    await state_service.store_state(state, browser_binding)

    authorization_url = build_github_authorization_url(
        state=state,
    )

    response = RedirectResponse(
        url=authorization_url,
        status_code=302,
    )
    response.set_cookie(
        OAUTH_BROWSER_COOKIE,
        browser_binding,
        max_age=OAuthStateService.STATE_TTL_SECONDS,
        httponly=True,
        secure=settings.APP_ENV != "development",
        samesite="lax",
        path=f"{settings.API_V1_PREFIX}/auth",
    )
    return response

@router.get(
    "/github/callback",
    summary="Handle GitHub OAuth callback",
)
async def github_callback(
    request: Request,
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    """Authenticate a DevPilot user through GitHub OAuth."""

    browser_binding = request.cookies.get(OAUTH_BROWSER_COOKIE)

    if not state or not browser_binding:
        return _frontend_oauth_redirect("oauth_state_invalid")

    state_service = OAuthStateService(redis_client)
    try:
        is_valid = await state_service.validate_and_consume_state(
            state,
            browser_binding,
        )
    except RedisError:
        return _frontend_oauth_redirect("oauth_failed")

    if not is_valid:
        return _frontend_oauth_redirect("oauth_state_invalid")

    if error:
        return _frontend_oauth_redirect("oauth_denied")

    if not code:
        return _frontend_oauth_redirect("oauth_code_missing")

    # 2. Exchange authorization code for GitHub access token
    github_service = GitHubOAuthService()

    try:
        github_access_token = (
            await github_service.exchange_code_for_token(code)
        )

    # 3. Get GitHub user
        github_user = await github_service.get_github_user(
            github_access_token
        )

    # 4. Get primary verified GitHub email
        github_email = (
            await github_service.get_primary_github_email(
                github_access_token
            )
        )

        if not github_email:
            raise AuthenticationError(
                "A verified GitHub email is required."
            )

    # 5. Synchronize User + GitHubAccount
        github_account_service = GitHubAccountService(db)

        user = await github_account_service.synchronize(
            github_user=github_user,
            access_token=github_access_token,
            email=github_email,
        )

    # 6. Create DevPilot JWT + refresh session
        auth_service = AuthService(db)

        tokens = await auth_service.create_authentication_tokens(
            user_id=str(user.id),
        )

        handoff_service = OAuthHandoffService(redis_client)

        handoff_code = await handoff_service.create_handoff(
            access_token=tokens.access_token,
            refresh_token=tokens.refresh_token,
            token_type=tokens.token_type,
            expires_in=tokens.expires_in,
        )

        await db.commit()
    except (AppException, RedisError):
        await db.rollback()
        return _frontend_oauth_redirect("oauth_failed")

    frontend_url = settings.FRONTEND_OAUTH_CALLBACK_URL

    response = RedirectResponse(
        url=f"{frontend_url}?{urlencode({'code': handoff_code})}",
        status_code=302,
    )
    response.delete_cookie(
        OAUTH_BROWSER_COOKIE,
        path=f"{settings.API_V1_PREFIX}/auth",
    )
    return response
    
@router.post(
    "/github/exchange",
    response_model=AuthTokenResponse,
    summary="Exchange GitHub OAuth handoff code",
)
async def github_oauth_exchange(
    request: GitHubOAuthExchangeRequest,
) -> AuthTokenResponse:
    """Exchange a one-time GitHub OAuth handoff code for DevPilot tokens."""

    handoff_service = OAuthHandoffService(redis_client)

    tokens = await handoff_service.consume_handoff(
        request.code,
    )

    if tokens is None:
        raise AuthenticationError(
            "Invalid or expired GitHub OAuth handoff code."
        )

    return AuthTokenResponse(
        access_token=tokens["access_token"],
        refresh_token=tokens["refresh_token"],
        token_type=tokens["token_type"],
        expires_in=int(tokens["expires_in"]),
    )
