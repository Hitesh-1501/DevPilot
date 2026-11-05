from unittest.mock import AsyncMock, MagicMock

import pytest

from github.branches import BranchManager, GitHubBranchProtectionError
from github.utils.exceptions import GitHubNotFoundError, GitHubPermissionError, GitHubValidationError


def run_immediate(coroutine):
    """Drive an async unit that only awaits deterministic mock responses."""

    try:
        coroutine.send(None)
    except StopIteration as completed:
        return completed.value
    raise AssertionError("The unit test unexpectedly attempted asynchronous I/O")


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
        {"default_branch": "master", "permissions": {"pull": True, "push": False}},
        {"object": {"sha": "a" * 40}},
    ])
    client.post = AsyncMock()

    result = await BranchManager(client).prepare_isolated_branch(
        "owner", "repo", 1, "publication",
        expected_default_branch="master", source_sha="a" * 40,
    )

    assert result == {
        "name": "devpilot/issue-1-publication", "status": "proposed_local", "created": False,
        "verified": False,
        "base_branch": "master", "base_sha": "a" * 40, "head_sha": None,
    }
    assert client.get.await_count == 2
    client.post.assert_not_awaited()


def test_prepares_from_configured_non_default_source_branch():
    client = MagicMock()
    client.get = AsyncMock(side_effect=[
        {"default_branch": "main", "permissions": {"pull": True, "push": False}},
        {"object": {"sha": "d" * 40}},
    ])
    client.post = AsyncMock()

    result = run_immediate(
        BranchManager(client).prepare_isolated_branch(
            "owner", "repo", 1, "publication",
            expected_default_branch="main", source_branch="develop", source_sha="d" * 40,
        )
    )

    assert result["base_branch"] == "develop"
    assert result["status"] == "proposed_local"
    assert "/git/ref/heads/develop" in client.get.await_args_list[1].args[0]
    client.post.assert_not_awaited()


@pytest.mark.asyncio
async def test_existing_future_remote_branch_does_not_block_local_proposal_intent():
    client = MagicMock()
    client.get = AsyncMock(side_effect=[
        {"default_branch": "main", "permissions": {"pull": True, "push": False}},
        {"object": {"sha": "a" * 40}},
        {"protected": False, "commit": {"sha": "f" * 40}},
    ])
    client.post = AsyncMock()

    result = await BranchManager(client).prepare_isolated_branch(
        "owner", "repo", 1, "publication",
        expected_default_branch="main", source_sha="a" * 40,
    )

    assert result["status"] == "proposed_local"
    assert client.get.await_count == 2
    client.post.assert_not_awaited()


@pytest.mark.asyncio
async def test_local_proposal_intent_still_requires_current_source_read_access():
    client = MagicMock()
    client.get = AsyncMock(side_effect=GitHubPermissionError("Repository access was revoked."))
    client.post = AsyncMock()

    with pytest.raises(GitHubPermissionError, match="revoked"):
        await BranchManager(client).prepare_isolated_branch(
            "owner", "repo", 1, "publication",
            expected_default_branch="main", source_sha="a" * 40,
        )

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
