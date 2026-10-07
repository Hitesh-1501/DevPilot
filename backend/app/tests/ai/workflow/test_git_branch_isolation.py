from unittest.mock import AsyncMock, MagicMock
import pytest

from github.branches import BranchManager, GitHubBranchProtectionError
from github.utils.exceptions import GitHubNotFoundError, GitHubPermissionError


def test_sanitize_branch_component():
    assert BranchManager.sanitize_branch_component("task-123") == "task-123"
    assert BranchManager.sanitize_branch_component("feat/weird*name!") == "feat-weird-name"
    assert BranchManager.sanitize_branch_component("...dots...") == "dots"


def test_build_isolated_branch_name():
    assert BranchManager.build_isolated_branch_name(42) == "devpilot/issue-42"
    assert BranchManager.build_isolated_branch_name(42, "T1.2") == "devpilot/issue-42-T1-2"
    assert BranchManager.build_isolated_branch_name(105, "add-auth-helper") == "devpilot/issue-105-add-auth-helper"


def test_validate_target_branch_rejects_protected():
    for protected in ["main", "master", "develop", "dev", "production", "prod"]:
        with pytest.raises(GitHubBranchProtectionError, match="protected branch"):
            BranchManager.validate_target_branch(protected)

    # Rejection of repository default branch
    with pytest.raises(GitHubBranchProtectionError, match="matches the repository default branch"):
        BranchManager.validate_target_branch("feature-staging", default_branch="feature-staging")


def test_validate_target_branch_accepts_valid():
    # Should not raise
    BranchManager.validate_target_branch("devpilot/issue-42-task-1", default_branch="main")


@pytest.mark.asyncio
async def test_ensure_isolated_branch_existing():
    client = MagicMock()
    # get_branch returns existing branch
    client.get = AsyncMock(return_value={"name": "devpilot/issue-42-t1", "commit": {"sha": "abc123"}})
    manager = BranchManager(client)

    result = await manager.ensure_isolated_branch(
        "octocat", "Hello-World", 42, "t1", base_branch="main"
    )

    assert result["name"] == "devpilot/issue-42-t1"
    assert result["sha"] == "abc123"
    assert result["created"] is False


@pytest.mark.asyncio
async def test_ensure_isolated_branch_creates_new():
    client = MagicMock()
    # 1st get (get_branch) raises GitHubNotFoundError
    # 2nd get (get_ref_sha) returns base branch SHA
    client.get = AsyncMock(
        side_effect=[
            GitHubNotFoundError("Not Found"),
            {"object": {"sha": "base-sha-999"}},
        ]
    )
    # post (create ref) succeeds
    client.post = AsyncMock(
        return_value={"ref": "refs/heads/devpilot/issue-42-t1", "object": {"sha": "base-sha-999"}}
    )
    manager = BranchManager(client)

    result = await manager.ensure_isolated_branch(
        "octocat", "Hello-World", 42, "t1", base_branch="main"
    )

    assert result["name"] == "devpilot/issue-42-t1"
    assert result["sha"] == "base-sha-999"
    assert result["created"] is True

    # Check that post was called with correct ref and sha
    client.post.assert_awaited_once_with(
        "/repos/octocat/Hello-World/git/refs",
        json={"ref": "refs/heads/devpilot/issue-42-t1", "sha": "base-sha-999"},
    )
