from __future__ import annotations

from typing import Any

from github.repositories.models import RepositoryPage, RepositorySearchResult
from github.utils.client import GitHubClient


class RepositoryFetcher:
    """GitHub repository API operations."""

    def __init__(self, client: GitHubClient) -> None:
        self._client = client

    async def list_user_repositories(
        self,
        *,
        page: int = 1,
        per_page: int = 30,
    ) -> RepositoryPage:
        """List repositories accessible to the authenticated user."""

        response = await self._client.get_response(
            "/user/repos",
            params={
                "page": page,
                "per_page": per_page,
            },
        )

        repositories: list[dict[str, Any]] = response.json()

        pagination = self._client.get_pagination(response)

        return RepositoryPage(
            repositories=repositories,
            pagination=pagination,
        )

    @staticmethod
    def _validate_repository_identifier(
        owner: str,
        repo: str,
    ) -> None:
        if not owner.strip():
            raise ValueError("Repository owner is required.")

        if not repo.strip():
            raise ValueError("Repository name is required.")

    async def get_repository(
        self,
        owner: str,
        repo: str,
    ) -> dict[str, Any]:
        """Get repository details."""

        self._validate_repository_identifier(
            owner,
            repo,
        )

        return await self._client.get(
            f"/repos/{owner}/{repo}"
        )
    async def search_repositories(
        self,
        query: str,
        *,
        page: int = 1,
        per_page: int = 30,
    ) -> RepositorySearchResult:
        """Search GitHub repositories."""

        if not query.strip():
            raise ValueError(
                "Repository search query is required."
            )

        response = await self._client.get_response(
            "/search/repositories",
            params={
                "q": query,
                "page": page,
                "per_page": per_page,
            },
        )

        data = response.json()

        pagination = self._client.get_pagination(response)

        return RepositorySearchResult(
            total_count=data.get("total_count", 0),
            incomplete_results=data.get(
                "incomplete_results",
                False,
            ),
            repositories=data.get("items", []),
            pagination=pagination,
        )

    async def get_contents(
        self,
        owner: str,
        repo: str,
        *,
        path: str = "",
        ref: str | None = None,
    ) -> Any:
        """Get repository contents."""

        params: dict[str, str] = {}

        if ref is not None:
            params["ref"] = ref

        endpoint = f"/repos/{owner}/{repo}/contents/{path}"

        return await self._client.get(
            endpoint,
            params=params or None,
        )