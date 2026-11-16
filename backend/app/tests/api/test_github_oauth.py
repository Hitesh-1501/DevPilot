import pytest
from httpx import AsyncClient
from app.schemas.auth import AuthTokenResponse
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace
from uuid import uuid4

from app.core.security import create_access_token
from app.core.config import settings
from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.user import User
from app.repositories.github_account_repository import GitHubAccountRepository
from app.repositories.user_repository import UserRepository
from app.schemas.github import GitHubUser
from app.services.github_oauth_service import GitHubOAuthToken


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
        ) as build_url,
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
    assert "devpilot_oauth_browser_v2=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    assert "repo" in build_url.call_args.kwargs["scopes"].split(",")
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
    assert response.headers["location"].endswith(
        "?error=oauth_state_invalid&purpose=identity"
    )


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
    assert response.headers["location"].endswith(
        "?error=oauth_state_invalid&purpose=identity"
    )


@pytest.mark.asyncio
async def test_github_callback_invalid_state(
    client: AsyncClient,
):
    with patch("app.api.v1.auth.OAuthStateService") as mock_state:
        mock_state.return_value.consume_state = AsyncMock(
            return_value=None
        )
        client.cookies.set(
            "devpilot_oauth_browser_v2",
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
    assert response.headers["location"].endswith(
        "?error=oauth_state_invalid&purpose=identity"
    )


@pytest.mark.asyncio
async def test_github_authorization_denied(
    client: AsyncClient,
):
    with patch("app.api.v1.auth.OAuthStateService") as mock_state:
        mock_state.return_value.consume_state = AsyncMock(
            return_value={"purpose": "identity"}
        )
        client.cookies.set(
            "devpilot_oauth_browser_v2",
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
    assert response.headers["location"].endswith(
        "?error=oauth_denied&purpose=identity"
    )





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
        mock_state.return_value.consume_state = (
            AsyncMock(return_value={"purpose": "identity"})
        )

        mock_github.return_value.exchange_code_for_token = (
            AsyncMock(
                return_value=GitHubOAuthToken(
                    access_token="github-token",
                    granted_scopes=["read:user", "repo", "user:email"],
                )
            )
        )

        mock_github.return_value.get_github_user = (
            AsyncMock(
                return_value=GitHubUser(
                    id=12345,
                    login="testuser",
                    avatar_url=None,
                    html_url="https://github.com/testuser",
                )
            )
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
            "devpilot_oauth_browser_v2",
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
    mock_account.return_value.synchronize.assert_awaited_once_with(
        github_user=mock_github.return_value.get_github_user.return_value,
        access_token="github-token",
        email="test@example.com",
        granted_scopes=["read:user", "repo", "user:email"],
    )


@pytest.mark.asyncio
async def test_github_callback_persists_a_new_user_and_linked_account(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
):
    """A completed OAuth callback must persist both account-owned records."""

    suffix = uuid4().hex
    github_id = uuid4().int % 2_000_000_000
    email = f"oauth-{suffix}@example.test"
    username = f"oauth_{suffix[:12]}"
    github_user = GitHubUser(
        id=github_id,
        login=username,
        avatar_url="https://avatars.example.test/user.png",
        html_url=f"https://github.com/{username}",
    )
    monkeypatch.setattr(
        settings,
        "GITHUB_TOKEN_ENCRYPTION_KEYS",
        "test-v1:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
    )
    monkeypatch.setattr(settings, "GITHUB_TOKEN_ACTIVE_KEY_ID", "test-v1")

    with (
        patch("app.api.v1.auth.OAuthStateService") as mock_state,
        patch("app.api.v1.auth.GitHubOAuthService") as mock_github,
        patch("app.api.v1.auth.OAuthHandoffService") as mock_handoff,
    ):
        mock_state.return_value.consume_state = AsyncMock(
            return_value={"purpose": "identity"}
        )
        mock_github.return_value.exchange_code_for_token = AsyncMock(
            return_value=GitHubOAuthToken(
                access_token="synthetic-oauth-token",
                granted_scopes=["read:user", "user:email", "repo"],
            )
        )
        mock_github.return_value.get_github_user = AsyncMock(
            return_value=github_user
        )
        mock_github.return_value.get_primary_github_email = AsyncMock(
            return_value=email
        )
        mock_handoff.return_value.create_handoff = AsyncMock(
            return_value="persisted-account-handoff"
        )
        client.cookies.set(
            "devpilot_oauth_browser_v2",
            "browser-binding",
            path="/api/v1/auth",
        )

        response = await client.get(
            "/api/v1/auth/github/callback",
            params={"code": "new-user-code", "state": "new-user-state"},
            follow_redirects=False,
        )

    assert response.status_code == 302
    assert response.headers["location"].endswith(
        "?code=persisted-account-handoff"
    )

    async with AsyncSessionLocal() as db:
        user = await UserRepository.get_by_email(db, email)
        account = await GitHubAccountRepository(db).get_by_github_id(github_id)
        assert user is not None
        assert account is not None
        assert account.user_id == user.id
        assert account.github_username == username
        assert account.access_token is None
        assert account.access_token_ciphertext
        assert account.access_token_key_id == "test-v1"
        await db.delete(user)
        await db.commit()


@pytest.mark.asyncio
async def test_private_authorization_requires_explicit_authenticated_action(
    client: AsyncClient,
):
    async with AsyncSessionLocal() as db:
        user = User(
            email=f"private-oauth-{uuid4()}@example.test",
            username=f"private_oauth_{uuid4().hex[:8]}",
        )
        db.add(user)
        await db.flush()
        account = GitHubAccount(
            user_id=user.id,
            github_id=uuid4().int % 2_000_000_000,
            github_username=f"private-fixture-{uuid4().hex[:8]}",
            access_token=None,
            access_token_ciphertext="synthetic-encrypted-fixture",
            access_token_nonce="synthetic-nonce",
            access_token_key_id="test-v1",
        )
        db.add(account)
        await db.commit()
        token = create_access_token(str(user.id))

    with (
        patch("app.api.v1.auth.GitHubTokenCipher.from_settings"),
        patch("app.api.v1.auth.generate_oauth_state", return_value="private-state"),
        patch(
            "app.api.v1.auth.build_github_authorization_url",
            return_value="https://github.test/authorize-private",
        ) as build_url,
        patch("app.api.v1.auth.OAuthStateService") as state_service,
    ):
        state_service.STATE_TTL_SECONDS = 600
        state_service.return_value.store_state = AsyncMock()
        response = await client.post(
            "/api/v1/auth/github/private",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 200
    assert response.json()["authorization_url"] == (
        "https://github.test/authorize-private"
    )
    cookie = response.headers["set-cookie"]
    assert "devpilot_oauth_browser_v2=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=lax" in cookie
    state_service.return_value.store_state.assert_awaited_once()
    _, stored_binding = state_service.return_value.store_state.await_args.args
    assert stored_binding
    assert state_service.return_value.store_state.await_args.kwargs == {
        "purpose": "private_repository",
        "user_id": str(user.id),
        "github_id": account.github_id,
    }
    assert "repo" in build_url.call_args.kwargs["scopes"].split(",")


@pytest.mark.asyncio
async def test_private_callback_rejects_missing_granted_repo_scope(
    client: AsyncClient,
):
    bound_user_id = uuid4()
    account = SimpleNamespace(
        user_id=bound_user_id,
        github_id=424242,
    )
    with (
        patch("app.api.v1.auth.OAuthStateService") as state_service,
        patch("app.api.v1.auth.GitHubOAuthService") as github_service,
        patch("app.api.v1.auth.GitHubAccountRepository") as account_repository,
        patch("app.api.v1.auth.GitHubTokenCipher.from_settings") as cipher_factory,
    ):
        state_service.return_value.consume_state = AsyncMock(
            return_value={
                "purpose": "private_repository",
                "user_id": str(bound_user_id),
                "github_id": account.github_id,
            }
        )
        github_service.return_value.exchange_code_for_token = AsyncMock(
            return_value=GitHubOAuthToken(
                access_token="synthetic-token",
                granted_scopes=["read:user", "user:email"],
            )
        )
        github_service.return_value.get_github_user = AsyncMock(
            return_value=GitHubUser(
                id=account.github_id,
                login="private-fixture",
                avatar_url=None,
                html_url="https://github.test/private-fixture",
            )
        )
        github_service.return_value.get_primary_github_email = AsyncMock(
            return_value="private@example.test"
        )
        account_repository.return_value.get_by_user_id = AsyncMock(
            return_value=account
        )
        client.cookies.set(
            "devpilot_oauth_browser_v2",
            "browser-binding",
            path="/api/v1/auth",
        )

        response = await client.get(
            "/api/v1/auth/github/callback",
            params={"code": "private-code", "state": "private-state"},
            follow_redirects=False,
        )

    assert response.status_code == 302
    assert response.headers["location"].endswith(
        "?error=private_scope_missing&purpose=private_repository"
    )
    cipher_factory.assert_not_called()
