from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from app.schemas.github_configuration import ConfigurationValidationRequest
from app.services.project_configuration_validation_service import (
    ProjectConfigurationValidationService,
)
from github.repositories.models import RepositoryPermissions
from github.utils.exceptions import GitHubNotFoundError


def _service_with_owned_repository():
    service = ProjectConfigurationValidationService(AsyncMock())
    account = SimpleNamespace(id=uuid4(), access_token="encrypted-token")
    repository = SimpleNamespace(
        id=uuid4(),
        github_account_id=account.id,
        owner="owner",
        name="repo",
    )
    service.repository_repository.get_by_id = AsyncMock(
        return_value=repository
    )
    service.github_account_repository.get_by_user_id = AsyncMock(
        return_value=account
    )
    return service, repository


@pytest.mark.asyncio
async def test_read_only_configuration_does_not_require_push_permission():
    service, repository = _service_with_owned_repository()
    client = AsyncMock()
    fetcher = AsyncMock()
    fetcher.get_branch.return_value = {"name": "feature/nested"}
    fetcher.get_repository_permissions.return_value = RepositoryPermissions(
        pull=True,
        push=False,
        admin=False,
    )

    with (
        patch(
            "app.services.project_configuration_validation_service."
            "GitHubAccountClientService.create_client",
            return_value=client,
        ),
        patch(
            "app.services.project_configuration_validation_service."
            "RepositoryFetcher",
            return_value=fetcher,
        ),
    ):
        result = await service.validate(
            ConfigurationValidationRequest(
                repository_id=repository.id,
                configured_branch="feature/nested",
                draft_pull_requests_enabled=False,
            ),
            uuid4(),
        )

    assert result.valid is True
    fetcher.get_branch.assert_awaited_once_with(
        "owner", "repo", "feature/nested"
    )
    client.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_draft_pull_requests_require_push_and_missing_branch_is_rejected():
    service, repository = _service_with_owned_repository()
    client = AsyncMock()
    fetcher = AsyncMock()
    fetcher.get_branch.side_effect = GitHubNotFoundError("missing")
    fetcher.get_repository_permissions.return_value = RepositoryPermissions(
        pull=True,
        push=False,
        admin=False,
    )

    with (
        patch(
            "app.services.project_configuration_validation_service."
            "GitHubAccountClientService.create_client",
            return_value=client,
        ),
        patch(
            "app.services.project_configuration_validation_service."
            "RepositoryFetcher",
            return_value=fetcher,
        ),
    ):
        result = await service.validate(
            ConfigurationValidationRequest(
                repository_id=repository.id,
                configured_branch="missing",
                draft_pull_requests_enabled=True,
            ),
            uuid4(),
        )

    assert result.valid is False
    assert result.errors == [
        "Configured branch does not exist.",
        "Create draft pull requests permission is required.",
    ]


@pytest.mark.asyncio
async def test_foreign_repository_is_rejected_without_calling_github():
    service, repository = _service_with_owned_repository()
    repository.github_account_id = uuid4()

    with patch(
        "app.services.project_configuration_validation_service."
        "GitHubAccountClientService.create_client"
    ) as create_client:
        result = await service.validate(
            ConfigurationValidationRequest(
                repository_id=repository.id,
                configured_branch="main",
            ),
            uuid4(),
        )

    assert result.valid is False
    assert result.errors == [
        "Repository does not belong to your GitHub account."
    ]
    create_client.assert_not_called()
