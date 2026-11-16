import secrets
import uuid
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Query, Request

from app.api.dependencies import AuthServiceDependency, CurrentUser
from app.schemas.user import UserResponse
from app.schemas.auth import (
    AuthTokenResponse,
    GitHubOAuthExchangeRequest,
    MessageResponse,
    RefreshTokenRequest,
    GitHubPrivateAuthorizationResponse,
    GitHubConnectionStatusResponse,
)
from fastapi.responses import JSONResponse, RedirectResponse
from redis.exceptions import RedisError

from app.utils.github_oauth import (
    build_github_authorization_url,
    generate_oauth_state,
)
from app.core.exceptions import AppException, AuthenticationError
from app.services.oauth_state_service import OAuthStateService
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db
from app.services.auth_service import AuthService
from app.repositories.project_configuration_repository import (
    ProjectConfigurationRepository,
)
from app.services.github_account_service import GitHubAccountService
from app.repositories.github_account_repository import GitHubAccountRepository
from app.security.github_token_cipher import GitHubTokenCipher
from app.services.github_oauth_service import GitHubOAuthService
from app.services.oauth_handoff_service import OAuthHandoffService
from app.core.redis import redis_client
from app.core.config import settings




router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)

OAUTH_BROWSER_COOKIE = "devpilot_oauth_browser_v2"
LEGACY_OAUTH_BROWSER_COOKIE = "devpilot_oauth_browser"
OAUTH_COOKIE_PATH = f"{settings.API_V1_PREFIX}/auth"


def _oauth_cookie_is_secure() -> bool:
    """Use secure cookies outside explicit local/test environments."""

    return settings.APP_ENV.strip().lower() not in {
        "development",
        "dev",
        "test",
    }


def _frontend_oauth_redirect(error_code: str, *, purpose: str = "identity") -> RedirectResponse:
    query = urlencode({"error": error_code, "purpose": purpose})
    response = RedirectResponse(
        url=f"{settings.FRONTEND_OAUTH_CALLBACK_URL}?{query}",
        status_code=302,
    )
    response.delete_cookie(
        OAUTH_BROWSER_COOKIE,
        path=OAUTH_COOKIE_PATH,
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
        scopes=settings.GITHUB_PRIVATE_OAUTH_SCOPES,
    )

    response = RedirectResponse(
        url=authorization_url,
        status_code=302,
    )
    # A versioned cookie prevents a stale cookie created by an older DevPilot
    # checkout from being selected during the OAuth callback. The legacy name
    # is removed on the same narrow backend-only path.
    response.delete_cookie(
        LEGACY_OAUTH_BROWSER_COOKIE,
        path=OAUTH_COOKIE_PATH,
    )
    response.set_cookie(
        OAUTH_BROWSER_COOKIE,
        browser_binding,
        max_age=OAuthStateService.STATE_TTL_SECONDS,
        httponly=True,
        secure=_oauth_cookie_is_secure(),
        samesite="lax",
        path=OAUTH_COOKIE_PATH,
    )
    return response


@router.post(
    "/github/private",
    response_model=GitHubPrivateAuthorizationResponse,
    summary="Start explicit private-repository authorization",
)
async def github_private_authorization(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> JSONResponse:
    account = await GitHubAccountRepository(db).get_by_user_id(current_user.id)
    if account is None:
        raise AppException(
            message="Connect your GitHub identity before authorizing private repositories.",
            status_code=409,
            code="GITHUB_IDENTITY_REQUIRED",
        )
    # Fail before creating OAuth state when secure storage is unavailable.
    GitHubTokenCipher.from_settings()
    state = generate_oauth_state()
    browser_binding = secrets.token_urlsafe(32)
    await OAuthStateService(redis_client).store_state(
        state,
        browser_binding,
        purpose="private_repository",
        user_id=str(current_user.id),
        github_id=account.github_id,
    )
    authorization_url = build_github_authorization_url(
        state, scopes=settings.GITHUB_PRIVATE_OAUTH_SCOPES
    )
    response = JSONResponse(content={"authorization_url": authorization_url})
    response.delete_cookie(
        LEGACY_OAUTH_BROWSER_COOKIE,
        path=OAUTH_COOKIE_PATH,
    )
    response.set_cookie(
        OAUTH_BROWSER_COOKIE,
        browser_binding,
        max_age=OAuthStateService.STATE_TTL_SECONDS,
        httponly=True,
        secure=_oauth_cookie_is_secure(),
        samesite="lax",
        path=OAUTH_COOKIE_PATH,
    )
    return response


@router.get(
    "/github/connection",
    response_model=GitHubConnectionStatusResponse,
    summary="Get the connected GitHub authorization status",
)
async def github_connection_status(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> GitHubConnectionStatusResponse:
    account = await GitHubAccountRepository(db).get_by_user_id(current_user.id)
    if account is None:
        return GitHubConnectionStatusResponse(connected=False, private_access_status="not_connected")
    return GitHubConnectionStatusResponse(
        connected=True,
        github_username=account.github_username,
        private_access_status=account.connection_status,
        granted_scopes=account.granted_scopes or [],
        last_access_verified_at=account.last_access_verified_at,
        last_sync_completed_at=account.last_sync_completed_at,
        last_sync_status=account.last_sync_status,
        last_sync_error_category=account.last_sync_error_category,
    )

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
        oauth_context = await state_service.consume_state(
            state,
            browser_binding,
        )
    except RedisError:
        return _frontend_oauth_redirect("oauth_failed")

    if oauth_context is None:
        return _frontend_oauth_redirect("oauth_state_invalid")

    purpose = str(oauth_context.get("purpose") or "identity")

    if error:
        return _frontend_oauth_redirect("oauth_denied", purpose=purpose)

    if not code:
        return _frontend_oauth_redirect("oauth_code_missing", purpose=purpose)

    # 2. Exchange authorization code for GitHub access token
    github_service = GitHubOAuthService()

    try:
        github_token = (
            await github_service.exchange_code_for_token(code)
        )

    # 3. Get GitHub user
        github_user = await github_service.get_github_user(
            github_token.access_token
        )

    # 4. Get primary verified GitHub email
        github_email = (
            await github_service.get_primary_github_email(
                github_token.access_token
            )
        )

        if not github_email:
            raise AuthenticationError(
                "A verified GitHub email is required."
            )

        if purpose == "private_repository":
            stored_user_id = oauth_context.get("user_id")
            stored_github_id = oauth_context.get("github_id")
            try:
                bound_user_id = uuid.UUID(str(stored_user_id))
            except (TypeError, ValueError, AttributeError) as error:
                raise AuthenticationError(
                    "Private authorization state is invalid."
                ) from error
            account = await GitHubAccountRepository(db).get_by_user_id(
                bound_user_id
            )
            if (
                account is None
                or account.github_id != stored_github_id
                or github_user.id != stored_github_id
            ):
                raise AuthenticationError("GitHub account substitution was rejected.")
            if "repo" not in github_token.granted_scopes:
                return _frontend_oauth_redirect("private_scope_missing", purpose=purpose)
            encrypted = GitHubTokenCipher.from_settings().encrypt(github_token.access_token)
            await GitHubAccountRepository(db).update(
                account,
                access_token_ciphertext=encrypted.ciphertext,
                access_token_nonce=encrypted.nonce,
                access_token_key_id=encrypted.key_id,
                granted_scopes=github_token.granted_scopes,
                connection_status="private_authorized",
            )
            await db.commit()
            response = RedirectResponse(
                url=f"{settings.FRONTEND_OAUTH_CALLBACK_URL}?{urlencode({'private': 'authorized'})}",
                status_code=302,
            )
            response.delete_cookie(OAUTH_BROWSER_COOKIE, path=OAUTH_COOKIE_PATH)
            return response

    # 5. Synchronize User + GitHubAccount
        github_account_service = GitHubAccountService(db)

        user = await github_account_service.synchronize(
            github_user=github_user,
            access_token=github_token.access_token,
            email=github_email,
            granted_scopes=github_token.granted_scopes,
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
        return _frontend_oauth_redirect("oauth_failed", purpose=purpose)

    frontend_url = settings.FRONTEND_OAUTH_CALLBACK_URL

    response = RedirectResponse(
        url=f"{frontend_url}?{urlencode({'code': handoff_code})}",
        status_code=302,
    )
    response.delete_cookie(
        OAUTH_BROWSER_COOKIE,
        path=OAUTH_COOKIE_PATH,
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
