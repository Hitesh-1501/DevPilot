import pytest
from httpx import AsyncClient
from app.schemas.auth import AuthTokenResponse
from unittest.mock import AsyncMock, patch

from app.models.user import User


@pytest.mark.asyncio
async def test_github_login_sets_http_only_browser_binding(
    client: AsyncClient,
):
    with (
        patch(
            "app.api.v1.auth.generate_oauth_state",
            return_value="generated-state",
        ),
        patch(
            "app.api.v1.auth.build_github_authorization_url",
            return_value="https://github.com/login/oauth/authorize",
        ),
        patch("app.api.v1.auth.OAuthStateService") as mock_state,
    ):
        mock_state.STATE_TTL_SECONDS = 600
        mock_state.return_value.store_state = AsyncMock()
        response = await client.get(
            "/api/v1/auth/github",
            follow_redirects=False,
        )

    assert response.status_code == 302
    cookie = response.headers["set-cookie"]
    assert "devpilot_oauth_browser=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    mock_state.return_value.store_state.assert_awaited_once()
    assert mock_state.return_value.store_state.await_args.args[0] == (
        "generated-state"
    )


@pytest.mark.asyncio
async def test_github_callback_missing_code(
    client: AsyncClient,
):
    response = await client.get(
        "/api/v1/auth/github/callback",
        params={
            "state": "test-state",
        },
    )

    assert response.status_code == 302
    assert response.headers["location"].endswith("?error=oauth_state_invalid")


@pytest.mark.asyncio
async def test_github_callback_missing_state(
    client: AsyncClient,
):
    response = await client.get(
        "/api/v1/auth/github/callback",
        params={
            "code": "test-code",
        },
    )

    assert response.status_code == 302
    assert response.headers["location"].endswith("?error=oauth_state_invalid")


@pytest.mark.asyncio
async def test_github_callback_invalid_state(
    client: AsyncClient,
):
    with patch("app.api.v1.auth.OAuthStateService") as mock_state:
        mock_state.return_value.validate_and_consume_state = AsyncMock(
            return_value=False
        )
        client.cookies.set(
            "devpilot_oauth_browser",
            "browser-binding",
            path="/api/v1/auth",
        )
        response = await client.get(
            "/api/v1/auth/github/callback",
            params={
                "code": "fake-code",
                "state": "invalid-state",
            },
        )

    assert response.status_code == 302
    assert response.headers["location"].endswith("?error=oauth_state_invalid")


@pytest.mark.asyncio
async def test_github_authorization_denied(
    client: AsyncClient,
):
    with patch("app.api.v1.auth.OAuthStateService") as mock_state:
        mock_state.return_value.validate_and_consume_state = AsyncMock(
            return_value=True
        )
        client.cookies.set(
            "devpilot_oauth_browser",
            "browser-binding",
            path="/api/v1/auth",
        )
        response = await client.get(
            "/api/v1/auth/github/callback",
            params={
                "error": "access_denied",
                "state": "test-state",
            },
        )

    assert response.status_code == 302
    assert response.headers["location"].endswith("?error=oauth_denied")





@pytest.mark.asyncio
async def test_github_callback_success(
    client: AsyncClient,
):
    fake_user = User(
        id="test-user-id",
        email="test@example.com",
        username="testuser",
    )

    fake_tokens = AuthTokenResponse(
        access_token="test-access-token",
        refresh_token="test-refresh-token",
        token_type="bearer",
        expires_in=1800,
    )

    with (
        patch(
            "app.api.v1.auth.OAuthStateService"
        ) as mock_state,
        patch(
            "app.api.v1.auth.GitHubOAuthService"
        ) as mock_github,
        patch(
            "app.api.v1.auth.GitHubAccountService"
        ) as mock_account,
        patch(
            "app.api.v1.auth.AuthService"
        ) as mock_auth,
        patch(
            "app.api.v1.auth.OAuthHandoffService"
        ) as mock_handoff,
    ):
        mock_state.return_value.validate_and_consume_state = (
            AsyncMock(return_value=True)
        )

        mock_github.return_value.exchange_code_for_token = (
            AsyncMock(return_value="github-token")
        )

        mock_github.return_value.get_github_user = (
            AsyncMock()
        )

        mock_github.return_value.get_primary_github_email = (
            AsyncMock(return_value="test@example.com")
        )

        mock_account.return_value.synchronize = (
            AsyncMock(return_value=fake_user)
        )

        mock_auth.return_value.create_authentication_tokens = (
            AsyncMock(return_value=fake_tokens)
        )

        mock_handoff.return_value.create_handoff = (
            AsyncMock(return_value="test-handoff-code")
        )

        client.cookies.set(
            "devpilot_oauth_browser",
            "browser-binding",
            path="/api/v1/auth",
        )
        response = await client.get(
            "/api/v1/auth/github/callback",
            params={
                "code": "github-code",
                "state": "valid-state",
            },
            follow_redirects=False,
        )

    assert response.status_code in (302, 307)

    assert response.headers["location"] == (
        "http://localhost:5173/auth/github/callback"
        "?code=test-handoff-code"
    )
