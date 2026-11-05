from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from github.branches import GitHubBranchProtectionError
from github.publication import (
    GitHubPublisher,
    PublicationBranchMismatchError,
    PublicationUncertainError,
    PublishFile,
)
from github.utils.exceptions import (
    GitHubConnectionError,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubValidationError,
)


@pytest.mark.asyncio
async def test_protected_default_branch_is_rejected_before_remote_mutation():
    client = AsyncMock()
    publisher = GitHubPublisher(client)
    with pytest.raises(GitHubBranchProtectionError):
        await publisher.publish_commit(
            "acme", "shop", base_branch="main", base_sha="a" * 40,
            head_branch="main", message="unsafe", files=[PublishFile("app.py", "pass\n")],
        )
    client.post.assert_not_awaited()


@pytest.mark.asyncio
async def test_lost_blob_response_requires_reconciliation_and_is_not_retried():
    client = AsyncMock()
    client.get.side_effect = [
        {"default_branch": "main", "permissions": {"push": True}},
        {"object": {"sha": "a" * 40}},
        GitHubNotFoundError("publication branch not found"),
        {"sha": "a" * 40, "tree": {"sha": "e" * 40}},
    ]
    client.post.side_effect = GitHubConnectionError("timeout")
    publisher = GitHubPublisher(client)
    with pytest.raises(PublicationUncertainError, match="blob creation"):
        await publisher.publish_commit(
            "acme", "shop", base_branch="main", base_sha="a" * 40,
            head_branch="devpilot/issue-5-publication", message="safe",
            files=[PublishFile("app.py", "pass\n")],
        )
    assert client.post.await_count == 1


@pytest.mark.asyncio
async def test_ambiguous_pr_creation_reconciles_existing_remote_pr():
    client = AsyncMock()
    expected = {"number": 9, "html_url": "https://github.com/acme/shop/pull/9"}
    client.get.side_effect = [[], [expected]]
    client.post.side_effect = GitHubConnectionError("response lost")
    result = await GitHubPublisher(client).create_pull_request(
        "acme", "shop", head_branch="devpilot/issue-5-publication",
        base_branch="main", title="Fix", body="Verified body",
    )
    assert result == {"pr_number": 9, "pr_url": expected["html_url"]}
    assert client.post.await_count == 1


@pytest.mark.asyncio
async def test_reconciliation_rejects_remote_commit_with_unapproved_file_scope():
    client = AsyncMock()
    client.get.side_effect = [
        {"default_branch": "main", "permissions": {"push": True}},
        {"protected": False, "commit": {"sha": "c" * 40}},
        {"message": "safe", "parents": [{"sha": "a" * 40}]},
        {"files": [{"filename": "app.py"}, {"filename": ".github/workflows/unsafe.yml"}]},
    ]
    with pytest.raises(GitHubValidationError, match="file scope"):
        await GitHubPublisher(client).reconcile_publication(
            "acme", "shop", base_branch="main", base_sha="a" * 40,
            head_branch="devpilot/issue-5-publication", message="safe",
            files=[PublishFile("app.py", "pass\n")],
        )
    client.post.assert_not_awaited()


@pytest.mark.asyncio
async def test_pr_resume_rechecks_write_permission_before_remote_mutation():
    client = AsyncMock()
    client.get.return_value = {
        "default_branch": "main",
        "permissions": {"pull": True, "push": False},
    }
    with pytest.raises(GitHubPermissionError, match="contents write permission"):
        await GitHubPublisher(client).verify_pr_readiness(
            "acme", "shop", base_branch="main", base_sha="a" * 40,
            head_branch="devpilot/issue-5-publication", commit_sha="c" * 40,
        )
    client.post.assert_not_awaited()


@pytest.mark.asyncio
async def test_pr_resume_rejects_branch_that_no_longer_matches_saved_commit():
    client = AsyncMock()
    client.get.side_effect = [
        {"default_branch": "main", "permissions": {"push": True}},
        {"object": {"sha": "a" * 40}},
        {"protected": False, "commit": {"sha": "d" * 40}},
    ]
    with pytest.raises(PublicationBranchMismatchError, match="verified commit"):
        await GitHubPublisher(client).verify_pr_readiness(
            "acme", "shop", base_branch="main", base_sha="a" * 40,
            head_branch="devpilot/issue-5-publication", commit_sha="c" * 40,
        )
    client.post.assert_not_awaited()


@pytest.mark.asyncio
async def test_pr_resume_rejects_protected_publication_branch():
    client = AsyncMock()
    client.get.side_effect = [
        {"default_branch": "main", "permissions": {"push": True}},
        {"object": {"sha": "a" * 40}},
        {"protected": True, "commit": {"sha": "c" * 40}},
    ]
    with pytest.raises(GitHubBranchProtectionError):
        await GitHubPublisher(client).verify_pr_readiness(
            "acme", "shop", base_branch="main", base_sha="a" * 40,
            head_branch="devpilot/issue-5-publication", commit_sha="c" * 40,
        )
    client.post.assert_not_awaited()

