from __future__ import annotations

from typing import Any, Literal

from github.issues.models import (
    IssueCommentPage,
    IssueLabelPage,
    IssueMilestonePage,
    IssuePage,
    IssueSearchResult,
)
from github.utils.client import GitHubClient

IssueState = Literal["open", "closed", "all"]
MilestoneState = Literal["open", "closed", "all"]

_VALID_ISSUE_STATES = {"open", "closed", "all"}
_VALID_MILESTONE_STATES = {"open", "closed", "all"}


class IssueFetcher:
    """GitHub issue API operations."""

    def __init__(self, client: GitHubClient) -> None:
        self._client = client

    @staticmethod
    def _validate_repository_identifier(
        owner: str,
        repo: str,
    ) -> None:
        if not owner.strip():
            raise ValueError("Repository owner is required.")

        if not repo.strip():
            raise ValueError("Repository name is required.")

    @staticmethod
    def _validate_issue_number(issue_number: int) -> None:
        if issue_number <= 0:
            raise ValueError(
                "Issue number must be a positive integer."
            )

    @staticmethod
    def is_pull_request(issue: dict[str, Any]) -> bool:
        """Whether a GitHub "issue" object is actually a pull request.

        GitHub's issues API returns pull requests alongside real issues
        (a PR *is* an issue under the hood). Any item that carries a
        ``pull_request`` key is a PR, not an issue.
        """

        return "pull_request" in issue

    async def list_repository_issues(
        self,
        owner: str,
        repo: str,
        *,
        state: IssueState = "open",
        labels: list[str] | None = None,
        sort: Literal["created", "updated", "comments"] = "created",
        direction: Literal["asc", "desc"] = "desc",
        assignee: str | None = None,
        creator: str | None = None,
        milestone: str | None = None,
        since: str | None = None,
        page: int = 1,
        per_page: int = 30,
        include_pull_requests: bool = False,
    ) -> IssuePage:
        """List issues for a repository.

        By default, pull requests are filtered out of the results,
        since GitHub's REST API returns them alongside real issues.
        Because filtering happens after the request, a filtered page
        may contain fewer than ``per_page`` items even though more
        results exist — use ``pagination.has_next`` to decide whether
        to keep paging, not the returned item count.
        """

        self._validate_repository_identifier(owner, repo)

        if state not in _VALID_ISSUE_STATES:
            raise ValueError(
                f"Invalid issue state: {state!r}. "
                f"Expected one of {sorted(_VALID_ISSUE_STATES)}."
            )

        params: dict[str, Any] = {
            "state": state,
            "sort": sort,
            "direction": direction,
            "page": page,
            "per_page": per_page,
        }

        if labels:
            params["labels"] = ",".join(labels)

        if assignee is not None:
            params["assignee"] = assignee

        if creator is not None:
            params["creator"] = creator

        if milestone is not None:
            params["milestone"] = milestone

        if since is not None:
            params["since"] = since

        response = await self._client.get_response(
            f"/repos/{owner}/{repo}/issues",
            params=params,
        )

        issues: list[dict[str, Any]] = response.json()

        if not include_pull_requests:
            issues = [
                issue
                for issue in issues
                if not self.is_pull_request(issue)
            ]

        return IssuePage(
            issues=issues,
            pagination=self._client.get_pagination(response),
        )

    async def get_issue(
        self,
        owner: str,
        repo: str,
        issue_number: int,
    ) -> dict[str, Any]:
        """Get a single issue's details."""

        self._validate_repository_identifier(owner, repo)
        self._validate_issue_number(issue_number)

        return await self._client.get(
            f"/repos/{owner}/{repo}/issues/{issue_number}"
        )

    async def search_issues(
        self,
        query: str,
        *,
        sort: str | None = None,
        order: Literal["asc", "desc"] = "desc",
        page: int = 1,
        per_page: int = 30,
    ) -> IssueSearchResult:
        """Search issues (and pull requests) across GitHub.

        ``query`` follows GitHub's issue search qualifier syntax, e.g.
        ``"repo:owner/name is:issue is:open label:bug"``.
        """

        if not query.strip():
            raise ValueError(
                "Issue search query is required."
            )

        params: dict[str, Any] = {
            "q": query,
            "order": order,
            "page": page,
            "per_page": per_page,
        }

        if sort is not None:
            params["sort"] = sort

        response = await self._client.get_response(
            "/search/issues",
            params=params,
        )

        data = response.json()

        return IssueSearchResult(
            total_count=data.get("total_count", 0),
            incomplete_results=data.get(
                "incomplete_results",
                False,
            ),
            issues=data.get("items", []),
            pagination=self._client.get_pagination(response),
        )

    async def list_issue_comments(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        *,
        page: int = 1,
        per_page: int = 30,
    ) -> IssueCommentPage:
        """List comments on an issue."""

        self._validate_repository_identifier(owner, repo)
        self._validate_issue_number(issue_number)

        response = await self._client.get_response(
            f"/repos/{owner}/{repo}/issues/{issue_number}/comments",
            params={
                "page": page,
                "per_page": per_page,
            },
        )

        comments: list[dict[str, Any]] = response.json()

        return IssueCommentPage(
            comments=comments,
            pagination=self._client.get_pagination(response),
        )

    async def create_issue_comment(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        body: str,
    ) -> dict[str, Any]:
        """Post a comment on an issue (e.g. an AI-generated analysis)."""

        self._validate_repository_identifier(owner, repo)
        self._validate_issue_number(issue_number)

        if not body.strip():
            raise ValueError("Comment body is required.")

        return await self._client.post(
            f"/repos/{owner}/{repo}/issues/{issue_number}/comments",
            json={"body": body},
        )

    async def list_repository_labels(
        self,
        owner: str,
        repo: str,
        *,
        page: int = 1,
        per_page: int = 100,
    ) -> IssueLabelPage:
        """List labels defined on a repository."""

        self._validate_repository_identifier(owner, repo)

        response = await self._client.get_response(
            f"/repos/{owner}/{repo}/labels",
            params={
                "page": page,
                "per_page": per_page,
            },
        )

        labels: list[dict[str, Any]] = response.json()

        return IssueLabelPage(
            labels=labels,
            pagination=self._client.get_pagination(response),
        )

    async def list_repository_milestones(
        self,
        owner: str,
        repo: str,
        *,
        state: MilestoneState = "open",
        sort: Literal["due_on", "completeness"] = "due_on",
        direction: Literal["asc", "desc"] = "asc",
        page: int = 1,
        per_page: int = 100,
    ) -> IssueMilestonePage:
        """List milestones defined on a repository."""

        self._validate_repository_identifier(owner, repo)

        if state not in _VALID_MILESTONE_STATES:
            raise ValueError(
                f"Invalid milestone state: {state!r}. "
                f"Expected one of {sorted(_VALID_MILESTONE_STATES)}."
            )

        response = await self._client.get_response(
            f"/repos/{owner}/{repo}/milestones",
            params={
                "state": state,
                "sort": sort,
                "direction": direction,
                "page": page,
                "per_page": per_page,
            },
        )

        milestones: list[dict[str, Any]] = response.json()

        return IssueMilestonePage(
            milestones=milestones,
            pagination=self._client.get_pagination(response),
        )
