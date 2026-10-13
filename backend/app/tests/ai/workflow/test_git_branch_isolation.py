from unittest.mock import AsyncMock, MagicMock

import pytest

from github.branches import BranchManager, GitHubBranchProtectionError
from github.utils.exceptions import GitHubNotFoundError, GitHubPermissionError, GitHubValidationError


def test_branch_names_and_protected_targets():
    assert BranchManager.build_isolated_branch_name(42, "run-a1") == "devpilot/issue-42-run-a1"
    for name in ("main", "master", "develop", "dev", "production", "prod"):
        with pytest.raises(GitHubBranchProtectionError):
            BranchManager.validate_target_branch(name, "main")


@pytest.mark.asyncio
async def test_creates_and_rechecks_remote_branch_at_exact_sha():
    client = MagicMock()
    client.get = AsyncMock(side_effect=[
        {"default_branch": "main", "permissions": {"push": True}},
        {"object": {"sha": "a" * 40}},
        GitHubNotFoundError("missing"),
        {"protected": False, "commit": {"sha": "a" * 40}},
    ])
    client.post = AsyncMock(return_value={"object": {"sha": "a" * 40}})
    result = await BranchManager(client).ensure_isolated_branch(
        "acme", "app", 7, "run-1", expected_default_branch="main", source_sha="a" * 40)
    assert result["status"] == "created_remote" and result["head_sha"] == "a" * 40


@pytest.mark.asyncio
async def test_prepares_publication_branch_without_remote_write():
    client = MagicMock()
    client.get = AsyncMock(side_effect=[
        {"default_branch": "master", "permissions": {"push": True}},
        {"object": {"sha": "a" * 40}},
        GitHubNotFoundError("missing"),
    ])
    client.post = AsyncMock()

    result = await BranchManager(client).prepare_isolated_branch(
        "owner", "repo", 1, "publication",
        expected_default_branch="master", source_sha="a" * 40,
    )

    assert result == {
        "name": "devpilot/issue-1-publication", "status": "proposed", "created": False,
        "base_branch": "master", "base_sha": "a" * 40, "head_sha": None,
    }
    client.post.assert_not_awaited()


@pytest.mark.asyncio
async def test_rejects_permission_revision_and_protected_existing_branch():
    client = MagicMock(); client.get = AsyncMock(return_value={"default_branch": "main", "permissions": {"push": False}})
    with pytest.raises(GitHubPermissionError):
        await BranchManager(client).ensure_isolated_branch(
            "acme", "app", 1, "run-1", expected_default_branch="main", source_sha="a" * 40)

    client.get = AsyncMock(side_effect=[
        {"default_branch": "main", "permissions": {"push": True}}, {"object": {"sha": "b" * 40}},
    ])
    with pytest.raises(GitHubValidationError, match="revision changed"):
        await BranchManager(client).ensure_isolated_branch(
            "acme", "app", 1, "run-1", expected_default_branch="main", source_sha="a" * 40)

    client.get = AsyncMock(side_effect=[
        {"default_branch": "main", "permissions": {"push": True}}, {"object": {"sha": "a" * 40}},
        {"protected": True, "commit": {"sha": "a" * 40}},
    ])
    with pytest.raises(GitHubBranchProtectionError):
        await BranchManager(client).ensure_isolated_branch(
            "acme", "app", 1, "run-1", expected_default_branch="main", source_sha="a" * 40)
