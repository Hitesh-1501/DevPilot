import httpx
import pytest

from app.core.exceptions import AppException
from app.services.github_oauth_service import GitHubOAuthService


@pytest.mark.asyncio
async def test_exchange_code_for_token_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Valid GitHub authorization code should return an access token."""

    class MockAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            pass

        async def post(self, *args, **kwargs):
            return httpx.Response(
                status_code=200,
                json={
                    "access_token": "test-github-access-token",
                    "token_type": "bearer",
                    "scope": "read:user,user:email,repo",
                },
            )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda *args, **kwargs: MockAsyncClient(),
    )

    service = GitHubOAuthService()

    token = await service.exchange_code_for_token(
        "test-authorization-code"
    )

    assert token.access_token == "test-github-access-token"
    assert token.granted_scopes == ["read:user", "repo", "user:email"]


@pytest.mark.asyncio
async def test_exchange_code_requires_code() -> None:
    """Missing authorization code should return 400."""

    service = GitHubOAuthService()

    with pytest.raises(AppException) as exc_info:
        await service.exchange_code_for_token("")

    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "GITHUB_CODE_MISSING"


@pytest.mark.asyncio
async def test_github_connection_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GitHub connection failure should return 502."""

    class MockAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            pass

        async def post(self, *args, **kwargs):
            raise httpx.ConnectError(
                "Connection failed"
            )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda *args, **kwargs: MockAsyncClient(),
    )

    service = GitHubOAuthService()

    with pytest.raises(AppException) as exc_info:
        await service.exchange_code_for_token(
            "test-authorization-code"
        )

    assert exc_info.value.status_code == 502
    assert exc_info.value.code == "GITHUB_CONNECTION_ERROR"


@pytest.mark.asyncio
async def test_github_non_200_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Non-200 GitHub response should return 502."""

    class MockAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            pass

        async def post(self, *args, **kwargs):
            return httpx.Response(
                status_code=400,
                json={
                    "error": "bad_verification_code",
                },
            )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda *args, **kwargs: MockAsyncClient(),
    )

    service = GitHubOAuthService()

    with pytest.raises(AppException) as exc_info:
        await service.exchange_code_for_token(
            "invalid-code"
        )

    assert exc_info.value.status_code == 502
    assert exc_info.value.code == "GITHUB_TOKEN_EXCHANGE_ERROR"


@pytest.mark.asyncio
async def test_github_response_without_access_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing access token in GitHub response should return 502."""

    class MockAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            pass

        async def post(self, *args, **kwargs):
            return httpx.Response(
                status_code=200,
                json={
                    "token_type": "bearer",
                },
            )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda *args, **kwargs: MockAsyncClient(),
    )

    service = GitHubOAuthService()

    with pytest.raises(AppException) as exc_info:
        await service.exchange_code_for_token(
            "test-authorization-code"
        )

    assert exc_info.value.status_code == 502
    assert exc_info.value.code == "GITHUB_ACCESS_TOKEN_MISSING"


@pytest.mark.asyncio
async def test_get_github_user_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class MockAsyncClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, traceback):
            pass

        async def get(self, *args, **kwargs):
            return httpx.Response(
                status_code=200,
                json={
                    "id": 12345,
                    "login": "test-user",
                    "name": "Test User",
                    "email": "test@example.com",
                    "avatar_url": "https://example.com/avatar.png",
                    "html_url": "https://github.com/test-user",
                },
            )

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda *args, **kwargs: MockAsyncClient(),
    )

    service = GitHubOAuthService()

    user = await service.get_github_user(
        "test-github-access-token"
    )

    assert user.id == 12345
    assert user.login == "test-user"
    assert user.email == "test@example.com"
