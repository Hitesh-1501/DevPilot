from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from app.schemas.github import GitHubUser
from app.services.github_account_service import GitHubAccountService
from app.services.repository_sync_service import RepositorySyncService


def github_repository(repository_id: int) -> dict:
    return {
        "id": repository_id,
        "name": "shared",
        "full_name": "example/shared",
        "description": None,
        "private": True,
        "owner": {"login": "example"},
        "default_branch": "main",
        "html_url": "https://github.com/example/shared",
        "language": "Python",
        "updated_at": "2026-10-29T08:00:00Z",
    }


@pytest.mark.asyncio
async def test_repository_sync_lookup_is_scoped_to_github_account() -> None:
    first_account = uuid4()
    second_account = uuid4()
    repository_id = 42
    service = RepositorySyncService(AsyncMock())
    service.repository_repository = AsyncMock()
    service.repository_repository.get_by_github_id.return_value = None
    service.repository_repository.create.side_effect = [object(), object()]

    await service.sync_repository(first_account, github_repository(repository_id))
    await service.sync_repository(second_account, github_repository(repository_id))

    assert service.repository_repository.get_by_github_id.await_args_list[0].args == (
        first_account,
        repository_id,
    )
    assert service.repository_repository.get_by_github_id.await_args_list[1].args == (
        second_account,
        repository_id,
    )
    assert service.repository_repository.create.await_count == 2


@pytest.mark.asyncio
async def test_identity_login_does_not_downgrade_private_authorization() -> None:
    user = SimpleNamespace(id=uuid4())
    account = SimpleNamespace(
        user_id=user.id,
        connection_status="private_authorized",
        granted_scopes=["read:user", "user:email", "repo"],
    )
    service = GitHubAccountService(AsyncMock())
    service.github_repository = AsyncMock()
    service.github_repository.get_by_github_id.return_value = account
    service.github_repository.update.return_value = account
    github_user = GitHubUser(
        id=101,
        login="octocat",
        avatar_url=None,
        html_url="https://github.com/octocat",
    )

    with (
        patch("app.services.github_account_service.UserRepository.get_by_id", new=AsyncMock(return_value=user)),
        patch("app.services.github_account_service.UserRepository.update_last_login", new=AsyncMock(return_value=user)),
        patch("app.services.github_account_service.GitHubTokenCipher.from_settings") as cipher_factory,
    ):
        result = await service.synchronize(
            github_user,
            "identity-token-must-not-replace-private-token",
            "octocat@example.com",
            ["read:user", "user:email"],
        )

    assert result is user
    cipher_factory.assert_not_called()
    update_kwargs = service.github_repository.update.await_args.kwargs
    assert "access_token_ciphertext" not in update_kwargs
    assert "granted_scopes" not in update_kwargs
    assert "connection_status" not in update_kwargs


@pytest.mark.asyncio
async def test_reconciliation_is_explicitly_account_scoped() -> None:
    account_id = uuid4()
    service = RepositorySyncService(AsyncMock())
    service.repository_repository = AsyncMock()
    service.repository_repository.mark_unseen_unavailable.return_value = 2

    changed = await service.reconcile_complete_sync(account_id, {11, 12})

    assert changed == 2
    args = service.repository_repository.mark_unseen_unavailable.await_args.args
    assert args == (account_id, {11, 12})
