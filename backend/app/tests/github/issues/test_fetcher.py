from unittest.mock import AsyncMock, Mock

import httpx
import pytest

from app.core.config import settings
from app.services.github_account_client_service import (
    GitHubAccountClientService,
)
from app.models.github_account import GitHubAccount
from github.issues.fetcher import IssueFetcher
from github.utils.pagination import PaginationInfo


def _github_account() -> GitHubAccount:
    return GitHubAccount(
        user_id="test-user-id",
        github_id=123456789,
        github_username="testuser",
        access_token=settings.GITHUB_TEST_ACCESS_TOKEN,
    )


@pytest.mark.asyncio
async def test_list_repository_issues_returns_issue_page() -> None:
    client = AsyncMock()

    response = httpx.Response(
        200,
        json=[
            {
                "id": 1,
                "number": 42,
                "title": "Bug: crash on save",
                "state": "open",
            }
        ],
        headers={
            "Link": (
                '<https://api.github.com/repos/Hitesh-1501/'
                'DevPilot/issues?page=2>; rel="next", '
                '<https://api.github.com/repos/Hitesh-1501/'
                'DevPilot/issues?page=4>; rel="last"'
            )
        },
    )

    client.get_response.return_value = response

    client.get_pagination = Mock(
        return_value=PaginationInfo(
            next=(
                "https://api.github.com/repos/Hitesh-1501/"
                "DevPilot/issues?page=2"
            ),
            last=(
                "https://api.github.com/repos/Hitesh-1501/"
                "DevPilot/issues?page=4"
            ),
        )
    )

    fetcher = IssueFetcher(client)

    result = await fetcher.list_repository_issues(
        "Hitesh-1501",
        "DevPilot",
    )

    client.get_response.assert_awaited_once_with(
        "/repos/Hitesh-1501/DevPilot/issues",
        params={
            "state": "open",
            "sort": "created",
            "direction": "desc",
            "page": 1,
            "per_page": 30,
        },
    )

    assert len(result.issues) == 1
    assert result.issues[0]["number"] == 42

    assert result.pagination.has_next is True


@pytest.mark.asyncio
async def test_list_repository_issues_filters_out_pull_requests() -> None:
    client = AsyncMock()

    response = httpx.Response(
        200,
        json=[
            {
                "id": 1,
                "number": 42,
                "title": "Real issue",
            },
            {
                "id": 2,
                "number": 43,
                "title": "Actually a PR",
                "pull_request": {
                    "url": "https://api.github.com/repos/x/y/pulls/43"
                },
            },
        ],
    )

    client.get_response.return_value = response
    client.get_pagination.return_value = PaginationInfo()

    fetcher = IssueFetcher(client)

    result = await fetcher.list_repository_issues(
        "Hitesh-1501",
        "DevPilot",
    )

    assert len(result.issues) == 1
    assert result.issues[0]["number"] == 42


@pytest.mark.asyncio
async def test_list_repository_issues_can_include_pull_requests() -> None:
    client = AsyncMock()

    response = httpx.Response(
        200,
        json=[
            {"id": 1, "number": 42},
            {
                "id": 2,
                "number": 43,
                "pull_request": {"url": "https://example.com"},
            },
        ],
    )

    client.get_response.return_value = response
    client.get_pagination.return_value = PaginationInfo()

    fetcher = IssueFetcher(client)

    result = await fetcher.list_repository_issues(
        "Hitesh-1501",
        "DevPilot",
        include_pull_requests=True,
    )

    assert len(result.issues) == 2


@pytest.mark.asyncio
async def test_list_repository_issues_passes_filters() -> None:
    client = AsyncMock()

    response = httpx.Response(200, json=[])

    client.get_response.return_value = response
    client.get_pagination.return_value = PaginationInfo()

    fetcher = IssueFetcher(client)

    await fetcher.list_repository_issues(
        "Hitesh-1501",
        "DevPilot",
        state="closed",
        labels=["bug", "urgent"],
        assignee="octocat",
        creator="octocat",
        milestone="3",
        since="2024-01-01T00:00:00Z",
        page=2,
        per_page=50,
    )

    client.get_response.assert_awaited_once_with(
        "/repos/Hitesh-1501/DevPilot/issues",
        params={
            "state": "closed",
            "sort": "created",
            "direction": "desc",
            "page": 2,
            "per_page": 50,
            "labels": "bug,urgent",
            "assignee": "octocat",
            "creator": "octocat",
            "milestone": "3",
            "since": "2024-01-01T00:00:00Z",
        },
    )


@pytest.mark.asyncio
async def test_list_repository_issues_rejects_invalid_state() -> None:
    client = AsyncMock()
    fetcher = IssueFetcher(client)

    with pytest.raises(ValueError, match="Invalid issue state"):
        await fetcher.list_repository_issues(
            "Hitesh-1501",
            "DevPilot",
            state="in-review",  # type: ignore[arg-type]
        )

    client.get_response.assert_not_awaited()


@pytest.mark.asyncio
async def test_list_repository_issues_rejects_empty_owner() -> None:
    client = AsyncMock()
    fetcher = IssueFetcher(client)

    with pytest.raises(ValueError, match="Repository owner is required"):
        await fetcher.list_repository_issues("", "DevPilot")

    client.get_response.assert_not_awaited()


@pytest.mark.asyncio
async def test_get_issue() -> None:
    client = AsyncMock()

    client.get.return_value = {
        "id": 1,
        "number": 42,
        "title": "Bug: crash on save",
        "state": "open",
        "body": "Steps to reproduce...",
    }

    fetcher = IssueFetcher(client)

    issue = await fetcher.get_issue(
        "Hitesh-1501",
        "DevPilot",
        42,
    )

    client.get.assert_awaited_once_with(
        "/repos/Hitesh-1501/DevPilot/issues/42"
    )

    assert issue["number"] == 42
    assert issue["title"] == "Bug: crash on save"


@pytest.mark.asyncio
async def test_get_issue_rejects_non_positive_issue_number() -> None:
    client = AsyncMock()
    fetcher = IssueFetcher(client)

    with pytest.raises(
        ValueError,
        match="Issue number must be a positive integer",
    ):
        await fetcher.get_issue("Hitesh-1501", "DevPilot", 0)

    client.get.assert_not_awaited()


@pytest.mark.asyncio
async def test_search_issues() -> None:
    client = AsyncMock()

    response = httpx.Response(
        200,
        json={
            "total_count": 12,
            "incomplete_results": False,
            "items": [
                {"id": 1, "number": 42, "title": "Bug: crash on save"}
            ],
        },
    )

    client.get_response.return_value = response
    client.get_pagination.return_value = PaginationInfo()

    fetcher = IssueFetcher(client)

    result = await fetcher.search_issues(
        "repo:Hitesh-1501/DevPilot is:issue is:open label:bug"
    )

    client.get_response.assert_awaited_once_with(
        "/search/issues",
        params={
            "q": "repo:Hitesh-1501/DevPilot is:issue is:open label:bug",
            "order": "desc",
            "page": 1,
            "per_page": 30,
        },
    )

    assert result.total_count == 12
    assert result.incomplete_results is False
    assert len(result.issues) == 1


@pytest.mark.asyncio
async def test_search_issues_rejects_empty_query() -> None:
    client = AsyncMock()
    fetcher = IssueFetcher(client)

    with pytest.raises(ValueError, match="Issue search query is required"):
        await fetcher.search_issues("   ")

    client.get_response.assert_not_awaited()


@pytest.mark.asyncio
async def test_list_issue_comments() -> None:
    client = AsyncMock()

    response = httpx.Response(
        200,
        json=[
            {"id": 1, "body": "Can you share logs?"},
            {"id": 2, "body": "Here they are."},
        ],
    )

    client.get_response.return_value = response
    client.get_pagination.return_value = PaginationInfo()

    fetcher = IssueFetcher(client)

    result = await fetcher.list_issue_comments(
        "Hitesh-1501",
        "DevPilot",
        42,
    )

    client.get_response.assert_awaited_once_with(
        "/repos/Hitesh-1501/DevPilot/issues/42/comments",
        params={"page": 1, "per_page": 30},
    )

    assert len(result.comments) == 2


@pytest.mark.asyncio
async def test_create_issue_comment() -> None:
    client = AsyncMock()

    client.post.return_value = {
        "id": 99,
        "body": "DevPilot AI analysis: this looks like a race condition.",
    }

    fetcher = IssueFetcher(client)

    comment = await fetcher.create_issue_comment(
        "Hitesh-1501",
        "DevPilot",
        42,
        "DevPilot AI analysis: this looks like a race condition.",
    )

    client.post.assert_awaited_once_with(
        "/repos/Hitesh-1501/DevPilot/issues/42/comments",
        json={
            "body": (
                "DevPilot AI analysis: this looks like a "
                "race condition."
            )
        },
    )

    assert comment["id"] == 99


@pytest.mark.asyncio
async def test_create_issue_comment_rejects_empty_body() -> None:
    client = AsyncMock()
    fetcher = IssueFetcher(client)

    with pytest.raises(ValueError, match="Comment body is required"):
        await fetcher.create_issue_comment(
            "Hitesh-1501",
            "DevPilot",
            42,
            "   ",
        )

    client.post.assert_not_awaited()


@pytest.mark.asyncio
async def test_list_repository_labels() -> None:
    client = AsyncMock()

    response = httpx.Response(
        200,
        json=[
            {"id": 1, "name": "bug", "color": "d73a4a"},
            {"id": 2, "name": "enhancement", "color": "a2eeef"},
        ],
    )

    client.get_response.return_value = response
    client.get_pagination.return_value = PaginationInfo()

    fetcher = IssueFetcher(client)

    result = await fetcher.list_repository_labels(
        "Hitesh-1501",
        "DevPilot",
    )

    client.get_response.assert_awaited_once_with(
        "/repos/Hitesh-1501/DevPilot/labels",
        params={"page": 1, "per_page": 100},
    )

    assert len(result.labels) == 2
    assert result.labels[0]["name"] == "bug"


@pytest.mark.asyncio
async def test_list_repository_milestones() -> None:
    client = AsyncMock()

    response = httpx.Response(
        200,
        json=[
            {"id": 1, "number": 1, "title": "v1.0", "state": "open"},
        ],
    )

    client.get_response.return_value = response
    client.get_pagination.return_value = PaginationInfo()

    fetcher = IssueFetcher(client)

    result = await fetcher.list_repository_milestones(
        "Hitesh-1501",
        "DevPilot",
    )

    client.get_response.assert_awaited_once_with(
        "/repos/Hitesh-1501/DevPilot/milestones",
        params={
            "state": "open",
            "sort": "due_on",
            "direction": "asc",
            "page": 1,
            "per_page": 100,
        },
    )

    assert result.milestones[0]["title"] == "v1.0"


@pytest.mark.asyncio
async def test_list_repository_milestones_rejects_invalid_state() -> None:
    client = AsyncMock()
    fetcher = IssueFetcher(client)

    with pytest.raises(ValueError, match="Invalid milestone state"):
        await fetcher.list_repository_milestones(
            "Hitesh-1501",
            "DevPilot",
            state="archived",  # type: ignore[arg-type]
        )

    client.get_response.assert_not_awaited()


def test_is_pull_request_detects_pull_requests() -> None:
    assert IssueFetcher.is_pull_request(
        {"number": 1, "pull_request": {"url": "https://example.com"}}
    ) is True

    assert IssueFetcher.is_pull_request({"number": 2}) is False


@pytest.mark.live_github
@pytest.mark.asyncio
async def test_list_repository_issues_integration() -> None:
    async with GitHubAccountClientService.create_client(
        _github_account()
    ) as github:
        fetcher = IssueFetcher(github)

        result = await fetcher.list_repository_issues(
            "Hitesh-1501",
            "DevPilot",
            state="all",
            per_page=10,
        )

    assert isinstance(result.issues, list)
    assert result.pagination is not None

    for issue in result.issues:
        assert "number" in issue
        assert "title" in issue
        assert not IssueFetcher.is_pull_request(issue)


@pytest.mark.live_github
@pytest.mark.asyncio
async def test_list_repository_labels_integration() -> None:
    async with GitHubAccountClientService.create_client(
        _github_account()
    ) as github:
        fetcher = IssueFetcher(github)

        result = await fetcher.list_repository_labels(
            "Hitesh-1501",
            "DevPilot",
        )

    assert isinstance(result.labels, list)

    for label in result.labels:
        assert "name" in label
        assert "color" in label
