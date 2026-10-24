from __future__ import annotations

from typing import Any

import httpx

from backend.app.core.config import settings

from github.utils.exceptions import (
    GitHubAuthenticationError,
    GitHubConnectionError,
    GitHubError,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubRateLimitError,
    GitHubServerError,
    GitHubValidationError,
)
from github.utils.pagination import (
    PaginationInfo,
    parse_link_header,
)

from github.utils.rate_limit import GitHubRateLimit


class GitHubClient:
    """Authenticated asynchronous GitHub REST API client."""

    def __init__(
        self,
        access_token: str,
        *,
        timeout: float = 10.0,
    ) -> None:
        if not access_token:
            raise ValueError("GitHub access token is required.")

        self._client = httpx.AsyncClient(
            base_url=settings.GITHUB_API_BASE_URL,
            timeout=timeout,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {access_token}",
                "X-GitHub-Api-Version": settings.GITHUB_API_VERSION,
                "User-Agent": "DevPilot",
            },
        )

        self.last_rate_limit: GitHubRateLimit | None = None

    async def _request_raw(
        self,
        method: str,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> httpx.Response:
        try:
            response = await self._client.request(
                method,
                endpoint,
                params=params,
                json=json,
            )

        except httpx.TimeoutException as exc:
            raise GitHubConnectionError(
                "GitHub request timed out."
            ) from exc

        except httpx.RequestError as exc:
            raise GitHubConnectionError(
                "Unable to communicate with GitHub."
            ) from exc

        self.last_rate_limit = (
            GitHubRateLimit.from_headers(response.headers)
        )

        if response.is_success:
            return response

        raise self._build_error(response)

    async def get(
        self,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
    ) -> Any:
        response = await self._request_raw(
            "GET",
            endpoint,
            params=params,
        )

        return self._parse_success_response(response)

    async def get_response(
        self,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
    ) -> httpx.Response:
        return await self._request_raw(
            "GET",
            endpoint,
            params=params,
        )

    async def graphql(
        self,
        query: str,
        *,
        variables: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute a read-only GitHub GraphQL query.

        DevPilot intentionally accepts only ``query`` operations here. Mutations
        continue to use the separately reviewed publication path.
        """

        normalized = query.lstrip()
        if not normalized.startswith("query"):
            raise ValueError("Only read-only GitHub GraphQL queries are allowed.")

        response = await self._request(
            "POST",
            "/graphql",
            json={"query": query, "variables": variables or {}},
        )
        if not isinstance(response, dict):
            raise GitHubError("GitHub returned an invalid GraphQL response.")
        errors = response.get("errors")
        if errors:
            raise GitHubError("GitHub could not complete the requested profile query.")
        data = response.get("data")
        if not isinstance(data, dict):
            raise GitHubError("GitHub returned no data for the requested profile query.")
        return data

    def get_pagination(
        self,
        response: httpx.Response,
    ) -> PaginationInfo:
        """Extract pagination information from a GitHub response."""

        return parse_link_header(
            response.headers.get("link")
        )
            
    async def post(
        self,
        endpoint: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        return await self._request(
            "POST",
            endpoint,
            json=json,
            params=params,
        )

    async def patch(
        self,
        endpoint: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        return await self._request(
            "PATCH",
            endpoint,
            json=json,
            params=params,
        )

    async def put(
        self,
        endpoint: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        return await self._request(
            "PUT",
            endpoint,
            json=json,
            params=params,
        )

    async def delete(
        self,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
    ) -> Any:
        return await self._request(
            "DELETE",
            endpoint,
            params=params,
        )

    async def _request(
        self,
        method: str,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
    ) -> Any:
        try:
            response = await self._client.request(
                method,
                endpoint,
                params=params,
                json=json,
            )

        except httpx.TimeoutException as exc:
            raise GitHubConnectionError(
                "GitHub request timed out."
            ) from exc

        except httpx.RequestError as exc:
            raise GitHubConnectionError(
                "Unable to communicate with GitHub."
            ) from exc

        self.last_rate_limit = GitHubRateLimit.from_headers(
            response.headers
        )

        if response.is_success:
            return self._parse_success_response(response)

        raise self._build_error(response)

    @staticmethod
    def _parse_success_response(
        response: httpx.Response,
    ) -> Any:
        if response.status_code == 204:
            return None

        if not response.content:
            return None

        try:
            return response.json()
        except ValueError as exc:
            raise GitHubError(
                "GitHub returned an invalid JSON response.",
                status_code=response.status_code,
            ) from exc

    @staticmethod
    def _build_error(
        response: httpx.Response,
    ) -> GitHubError:
        try:
            response_data = response.json()
        except ValueError:
            response_data = None

        status_code = response.status_code

        message = "GitHub API request failed."

        if isinstance(response_data, dict):
            github_message = response_data.get("message")

            if isinstance(github_message, str):
                message = github_message

        if status_code == 401:
            return GitHubAuthenticationError(
                message,
                status_code=status_code,
                response_data=response_data,
            )

        if status_code == 403:
            remaining = response.headers.get(
                "x-ratelimit-remaining"
            )

            if remaining == "0":
                return GitHubRateLimitError(
                    "GitHub API rate limit exceeded.",
                    status_code=status_code,
                    response_data=response_data,
                )

            return GitHubPermissionError(
                message,
                status_code=status_code,
                response_data=response_data,
            )

        if status_code == 404:
            return GitHubNotFoundError(
                message,
                status_code=status_code,
                response_data=response_data,
            )

        if status_code == 422:
            return GitHubValidationError(
                message,
                status_code=status_code,
                response_data=response_data,
            )

        if status_code == 429:
            return GitHubRateLimitError(
                "GitHub API rate limit exceeded.",
                status_code=status_code,
                response_data=response_data,
            )

        if 500 <= status_code <= 599:
            return GitHubServerError(
                message,
                status_code=status_code,
                response_data=response_data,
            )

        return GitHubError(
            message,
            status_code=status_code,
            response_data=response_data,
        )

    async def close(self) -> None:
        """Close the underlying HTTP client."""

        await self._client.aclose()

    async def __aenter__(self) -> GitHubClient:
        return self

    async def __aexit__(
        self,
        exc_type: Any,
        exc_value: Any,
        traceback: Any,
    ) -> None:
        await self.close()
