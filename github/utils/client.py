from __future__ import annotations

from typing import Any

import httpx


class GitHubClient:
    """Async client for authenticated GitHub REST API requests."""

    BASE_URL = "https://api.github.com"
    API_VERSION = "2026-03-10"
    USER_AGENT = "DevPilot"

    def __init__(
        self,
        access_token: str,
        *,
        timeout: float = 10.0,
    ) -> None:
        if not access_token:
            raise ValueError("GitHub access token is required.")

        self._client = httpx.AsyncClient(
            base_url=self.BASE_URL,
            timeout=timeout,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {access_token}",
                "X-GitHub-Api-Version": self.API_VERSION,
                "User-Agent": self.USER_AGENT,
            },
        )

    async def get(
        self,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
    ) -> Any:
        response = await self._client.get(
            endpoint,
            params=params,
        )

        response.raise_for_status()

        return response.json()

    async def post(
        self,
        endpoint: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        response = await self._client.post(
            endpoint,
            json=json,
            params=params,
        )

        response.raise_for_status()

        return response.json()

    async def patch(
        self,
        endpoint: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        response = await self._client.patch(
            endpoint,
            json=json,
            params=params,
        )

        response.raise_for_status()

        return response.json()

    async def put(
        self,
        endpoint: str,
        *,
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        response = await self._client.put(
            endpoint,
            json=json,
            params=params,
        )

        response.raise_for_status()

        return response.json()

    async def delete(
        self,
        endpoint: str,
        *,
        params: dict[str, Any] | None = None,
    ) -> Any:
        response = await self._client.delete(
            endpoint,
            params=params,
        )

        response.raise_for_status()

        if response.status_code == 204:
            return None

        return response.json()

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