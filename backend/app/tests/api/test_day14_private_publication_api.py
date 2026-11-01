from __future__ import annotations

from unittest.mock import patch
from uuid import uuid4

import pytest
from httpx import AsyncClient

from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.services.publication_service import PublicationService
from app.tests.api.test_publication_api import (
    DeterministicGitHub,
    PullRequestFailureGitHub,
    _draft,
)
from app.tests.api.test_workflows_api import (
    CodingLLM,
    PostChangeLLM,
    TASKS,
    _auth,
    _execution_patches,
    _seed,
    _start_verified,
)
from github.branches import GitHubBranchProtectionError
from github.publication import PublicationBranchMismatchError, PublicationSourceChangedError
from github.utils.exceptions import (
    GitHubAuthenticationError,
    GitHubConnectionError,
    GitHubPermissionError,
    GitHubRateLimitError,
)


@pytest.mark.parametrize(
    ("error", "expected_code"),
    [
        (GitHubAuthenticationError("private-auth-sentinel"), "GITHUB_REAUTHORIZATION_REQUIRED"),
        (GitHubPermissionError("private-permission-sentinel"), "GITHUB_REPOSITORY_WRITE_DENIED"),
        (GitHubRateLimitError("private-rate-sentinel"), "GITHUB_RATE_LIMITED"),
        (GitHubConnectionError("private-timeout-sentinel"), "GITHUB_PUBLICATION_CONNECTION_UNAVAILABLE"),
        (GitHubBranchProtectionError("private-branch-sentinel"), "GITHUB_PROTECTED_BRANCH"),
        (PublicationSourceChangedError("private-source-sentinel"), "PUBLICATION_SOURCE_CHANGED"),
        (PublicationBranchMismatchError("private-head-sentinel"), "PUBLICATION_BRANCH_MISMATCH"),
    ],
)
def test_private_publication_provider_failures_are_safely_classified(error, expected_code):
    code, message, _ = PublicationService._safe_github_failure(error)
    assert code == expected_code
    assert "sentinel" not in message


async def _completed_private_post_change(
    client: AsyncClient, *, repository_github_id: int | None = None
):
    seed = await _seed(
        tasks=[{**TASKS[0]}],
        visibility="private",
        repository_github_id=repository_github_id,
    )
    run = await _start_verified(client, seed)
    patches = _execution_patches(CodingLLM())
    with patches[0], patches[1], patches[2], patches[3]:
        completed = await client.post(
            f"/api/v1/workflows/{run['id']}/tasks/T1/execute",
            headers=_auth(seed),
        )
    assert completed.status_code == 200
    with patch(
        "app.services.workflow_service.get_llm_client", return_value=PostChangeLLM()
    ):
        validated = await client.post(
            f"/api/v1/workflows/{run['id']}/post-change", headers=_auth(seed)
        )
    assert validated.status_code == 200
    return seed, validated.json()


async def _prepare_and_approve(client: AsyncClient, seed, run, github):
    url = f"/api/v1/workflows/{run['id']}/publication"
    assert (
        await client.put(
            f"{url}/review",
            json={
                "decision": "approved",
                "rationale": "The exact validated private proposal is acceptable.",
            },
            headers=_auth(seed),
        )
    ).status_code == 200
    assert (
        await client.put(
            f"{url}/documentation", json=_draft(), headers=_auth(seed)
        )
    ).status_code == 200
    with patch(
        "app.services.publication_service.GitHubAccountClientService.create_client",
        return_value=github,
    ):
        prepared = await client.post(
            f"{url}/prepare",
            json={"commit_message": "Publish verified private changes"},
            headers=_auth(seed),
        )
    assert prepared.status_code == 200
    digest = prepared.json()["publication"]["approval_digest"]
    approved = await client.post(
        f"{url}/approve",
        json={"approval_digest": digest, "acknowledge_tests_not_run": True},
        headers=_auth(seed),
    )
    assert approved.status_code == 200
    return url, digest


@pytest.mark.asyncio
async def test_private_publication_requires_repo_scope_before_client_construction(
    client: AsyncClient,
):
    seed, run = await _completed_private_post_change(client)
    async with AsyncSessionLocal() as db:
        account = await db.get(GitHubAccount, seed["account"])
        account.granted_scopes = ["read:user"]
        account.connection_status = "identity_only"
        await db.commit()

    with patch(
        "app.services.publication_service.GitHubAccountClientService.create_client"
    ) as create_client:
        response = await client.put(
            f"/api/v1/workflows/{run['id']}/publication/review",
            json={"decision": "approved", "rationale": "Must remain local."},
            headers=_auth(seed),
        )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "PRIVATE_REPOSITORY_SCOPE_REQUIRED"
    create_client.assert_not_called()


@pytest.mark.asyncio
async def test_same_private_repository_identity_isolated_before_publication_client(
    client: AsyncClient,
):
    shared_github_id = uuid4().int % 2_000_000_000
    owner, run = await _completed_private_post_change(
        client, repository_github_id=shared_github_id
    )
    stranger = await _seed(
        tasks=[{**TASKS[0]}],
        visibility="private",
        repository_github_id=shared_github_id,
    )
    assert owner["repository"] != stranger["repository"]

    with patch(
        "app.services.publication_service.GitHubAccountClientService.create_client"
    ) as create_client:
        response = await client.post(
            f"/api/v1/workflows/{run['id']}/publication/execute",
            json={"approval_digest": "0" * 64},
            headers=_auth(stranger),
        )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "REPOSITORY_ACCESS_DENIED"
    create_client.assert_not_called()


@pytest.mark.asyncio
async def test_private_access_revoked_after_approval_blocks_remote_write(
    client: AsyncClient,
):
    seed, run = await _completed_private_post_change(client)
    github = DeterministicGitHub()
    url, digest = await _prepare_and_approve(client, seed, run, github)
    async with AsyncSessionLocal() as db:
        account = await db.get(GitHubAccount, seed["account"])
        account.granted_scopes = []
        account.connection_status = "reconnect_required"
        await db.commit()

    with patch(
        "app.services.publication_service.GitHubAccountClientService.create_client"
    ) as create_client:
        response = await client.post(
            f"{url}/execute",
            json={"approval_digest": digest},
            headers=_auth(seed),
        )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "PRIVATE_REPOSITORY_SCOPE_REQUIRED"
    create_client.assert_not_called()


@pytest.mark.asyncio
async def test_pr_only_retry_rechecks_write_permission_and_preserves_commit(
    client: AsyncClient,
):
    seed, run = await _completed_private_post_change(client)
    github = PullRequestFailureGitHub()
    url, digest = await _prepare_and_approve(client, seed, run, github)
    with patch(
        "app.services.publication_service.GitHubAccountClientService.create_client",
        return_value=github,
    ):
        first = await client.post(
            f"{url}/execute",
            json={"approval_digest": digest},
            headers=_auth(seed),
        )
    assert first.status_code == 200
    assert first.json()["publication"]["status"] == "changes_committed"
    commit_sha = first.json()["publication"]["commit_sha"]
    pulls_before = sum(1 for _, endpoint in github.mutations if endpoint.endswith("/pulls"))

    github_was_get = github.get

    async def read_only_get(endpoint, *, params=None):
        if endpoint == "/repos/acme/shop":
            return {"default_branch": "main", "permissions": {"pull": True}}
        return await github_was_get(endpoint, params=params)

    github.get = read_only_get
    with patch(
        "app.services.publication_service.GitHubAccountClientService.create_client",
        return_value=github,
    ):
        retry = await client.post(
            f"{url}/execute",
            json={"approval_digest": digest},
            headers=_auth(seed),
        )
    publication = retry.json()["publication"]
    assert retry.status_code == 200
    assert publication["status"] == "changes_committed"
    assert publication["commit_sha"] == commit_sha
    assert publication["error_code"] == "GITHUB_REPOSITORY_WRITE_DENIED"
    assert "PR permission denied" not in retry.text
    assert sum(1 for _, endpoint in github.mutations if endpoint.endswith("/pulls")) == pulls_before


@pytest.mark.asyncio
async def test_private_access_revoked_after_commit_blocks_pr_retry(
    client: AsyncClient,
):
    seed, run = await _completed_private_post_change(client)
    github = PullRequestFailureGitHub()
    url, digest = await _prepare_and_approve(client, seed, run, github)
    with patch(
        "app.services.publication_service.GitHubAccountClientService.create_client",
        return_value=github,
    ):
        committed = await client.post(
            f"{url}/execute",
            json={"approval_digest": digest},
            headers=_auth(seed),
        )
    commit_sha = committed.json()["publication"]["commit_sha"]
    async with AsyncSessionLocal() as db:
        account = await db.get(GitHubAccount, seed["account"])
        account.granted_scopes = []
        account.connection_status = "reconnect_required"
        await db.commit()

    with patch(
        "app.services.publication_service.GitHubAccountClientService.create_client"
    ) as create_client:
        retry = await client.post(
            f"{url}/execute",
            json={"approval_digest": digest},
            headers=_auth(seed),
        )
    assert retry.status_code == 403
    create_client.assert_not_called()
    saved = await client.get(url, headers=_auth(seed))
    assert saved.json()["publication"]["status"] == "changes_committed"
    assert saved.json()["publication"]["commit_sha"] == commit_sha
