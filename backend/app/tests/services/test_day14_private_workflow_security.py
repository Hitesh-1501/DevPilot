from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from app.core.exceptions import AppException
from app.api.v1.issues import _safe_github_read_error
from app.services.private_ai_authorization_service import PrivateAIDataAuthorizationService
from app.services.private_repository_access_service import PrivateRepositoryAccessService
from github.utils.exceptions import (
    GitHubAuthenticationError,
    GitHubConnectionError,
    GitHubPermissionError,
    GitHubRateLimitError,
)


def _identity(*, private: bool = True):
    user = SimpleNamespace(id=uuid4())
    account = SimpleNamespace(
        id=uuid4(), user_id=user.id, granted_scopes=["repo"], connection_status="private_authorized"
    )
    repository = SimpleNamespace(
        id=uuid4(), github_account_id=account.id,
        visibility="private" if private else "public", availability_status="available",
    )
    return user, account, repository


@pytest.mark.asyncio
async def test_cross_account_denied_before_any_client_can_be_constructed() -> None:
    user, account, repository = _identity()
    repository.github_account_id = uuid4()
    service = PrivateRepositoryAccessService(AsyncMock())
    with (
        patch("app.services.private_repository_access_service.GitHubAccountRepository.get_by_user_id", new=AsyncMock(return_value=account)),
        patch("app.services.private_repository_access_service.RepositoryRepository.get_by_id", new=AsyncMock(return_value=repository)),
    ):
        with pytest.raises(AppException) as raised:
            await service.require_owned_repository(user, repository.id, require_current_access=True)
    assert raised.value.code == "REPOSITORY_ACCESS_DENIED"


@pytest.mark.asyncio
async def test_private_remote_read_requires_repo_scope() -> None:
    user, account, repository = _identity()
    account.granted_scopes = ["read:user"]
    account.connection_status = "identity_only"
    service = PrivateRepositoryAccessService(AsyncMock())
    with (
        patch("app.services.private_repository_access_service.GitHubAccountRepository.get_by_user_id", new=AsyncMock(return_value=account)),
        patch("app.services.private_repository_access_service.RepositoryRepository.get_by_id", new=AsyncMock(return_value=repository)),
    ):
        with pytest.raises(AppException) as raised:
            await service.require_owned_repository(user, repository.id, require_current_access=True)
    assert raised.value.code == "PRIVATE_REPOSITORY_SCOPE_REQUIRED"


@pytest.mark.asyncio
async def test_historical_owned_record_remains_readable_after_revocation() -> None:
    user, account, repository = _identity()
    account.granted_scopes = []
    account.connection_status = "reconnect_required"
    repository.availability_status = "unavailable"
    service = PrivateRepositoryAccessService(AsyncMock())
    with (
        patch("app.services.private_repository_access_service.GitHubAccountRepository.get_by_user_id", new=AsyncMock(return_value=account)),
        patch("app.services.private_repository_access_service.RepositoryRepository.get_by_id", new=AsyncMock(return_value=repository)),
    ):
        resolved, resolved_account = await service.require_owned_repository(user, repository.id)
    assert resolved is repository
    assert resolved_account is account


@pytest.mark.asyncio
async def test_private_ai_authorization_is_bound_to_account_and_repository() -> None:
    user, account, repository = _identity()
    saved = SimpleNamespace(id=uuid4(), provider_identifier="mock:deterministic")
    service = PrivateAIDataAuthorizationService(AsyncMock())
    service.repository = AsyncMock()
    service.repository.get_bound.return_value = None

    with (
        patch("app.services.private_ai_authorization_service.configured_ai_provider_is_external", return_value=True),
        pytest.raises(AppException) as raised,
    ):
        await service.require(saved.id, user, account, repository)

    assert raised.value.code == "PRIVATE_AI_AUTHORIZATION_INVALID"


@pytest.mark.asyncio
async def test_public_repository_does_not_require_private_disclosure() -> None:
    user, account, repository = _identity(private=False)
    service = PrivateAIDataAuthorizationService(AsyncMock())
    assert await service.require(None, user, account, repository) is None


@pytest.mark.parametrize(
    ("error_type", "expected_code"),
    [
        (GitHubAuthenticationError, "GITHUB_REAUTHORIZATION_REQUIRED"),
        (GitHubPermissionError, "GITHUB_REPOSITORY_READ_DENIED"),
        (GitHubRateLimitError, "GITHUB_RATE_LIMITED"),
        (GitHubConnectionError, "GITHUB_CONNECTION_UNAVAILABLE"),
    ],
)
def test_private_provider_errors_do_not_echo_sensitive_payloads(
    error_type, expected_code
) -> None:
    sentinel = "PRIVATE_ISSUE_SOURCE_TOKEN_SENTINEL"
    public_error = _safe_github_read_error(
        error_type(sentinel, response_data={"private": sentinel})
    )
    assert public_error.code == expected_code
    assert sentinel not in str(public_error)
    assert sentinel not in public_error.message
