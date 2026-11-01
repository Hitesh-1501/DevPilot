from __future__ import annotations

from typing import Any

from urllib.parse import quote


from github.repositories.models import BranchPage, RepositoryPage, RepositoryPermissions, RepositorySearchResult
from github.utils.client import GitHubClient
from github.utils.exceptions import GitHubError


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
                "visibility": "all",
                "affiliation": "owner,collaborator,organization_member",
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


    @staticmethod
    def _encode_repository_path(path: str) -> str:
        """URL-encode a repository path while preserving separators."""

        if not path:
            return ""

        return quote(
            path.strip("/"),
            safe="/",
        )

    async def get_contents(
        self,
        owner: str,
        repo: str,
        *,
        path: str = "",
        ref: str | None = None,
    ) -> Any:
        """Get repository file or directory contents."""

        self._validate_repository_identifier(
            owner,
            repo,
        )

        if ref is not None and not ref.strip():
            raise ValueError(
                "Repository ref cannot be empty."
            )

        encoded_path = self._encode_repository_path(path)

        endpoint = (
            f"/repos/{owner}/{repo}/contents"
        )

        if encoded_path:
            endpoint += f"/{encoded_path}"

        params: dict[str, str] = {}

        if ref is not None:
            params["ref"] = ref

        return await self._client.get(
            endpoint,
            params=params or None,
        )

    async def list_branches(
        self,
        owner: str,
        repo: str,
        *,
        page: int = 1,
        per_page: int = 30,
    ) -> BranchPage:
        """List branches for a repository."""

        self._validate_repository_identifier(
            owner,
            repo,
        )

        response = await self._client.get_response(
            f"/repos/{owner}/{repo}/branches",
            params={
                "page": page,
                "per_page": per_page,
            },
        )

        branches = response.json()

        return BranchPage(
            branches=branches,
            pagination=self._client.get_pagination(response),
        )

    async def get_branch(
        self,
        owner: str,
        repo: str,
        branch: str,
    ) -> dict[str, Any]:
        """Get one branch by its exact name."""

        self._validate_repository_identifier(owner, repo)

        if not branch.strip():
            raise ValueError("Branch name is required.")

        encoded_branch = quote(branch, safe="")
        return await self._client.get(
            f"/repos/{owner}/{repo}/branches/{encoded_branch}"
        )


    async def get_repository_permissions(
        self,
        owner: str,
        repo: str,
    ) -> RepositoryPermissions:
        """Get authenticated user's permissions for a repository."""

        repository = await self.get_repository(
            owner,
            repo,
        )

        permissions = repository.get("permissions")

        if not isinstance(permissions, dict):
            raise GitHubError(
                "Repository response does not contain "
                "permissions."
            )

        return RepositoryPermissions(
            pull=bool(permissions.get("pull", False)),
            push=bool(permissions.get("push", False)),
            admin=bool(permissions.get("admin", False)),
        )
