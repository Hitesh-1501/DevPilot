"""Single-file content fetching (GitHub Contents API), size and rate-limit aware."""

import base64
from dataclasses import dataclass
from urllib.parse import quote

from github.utils.client import GitHubClient
from github.utils.exceptions import GitHubNotFoundError, GitHubRateLimitError

# Stop reading files once this few requests remain in the rate window.
RATE_LIMIT_RESERVE = 25


@dataclass(frozen=True)
class FetchedFile:
    path: str
    text: str | None
    size: int = 0
    skipped_reason: str | None = None  # too_large | binary | not_found | not_a_file


class RepositoryContentFetcher:
    def __init__(self, client: GitHubClient) -> None:
        self._client = client

    def _check_rate_limit(self) -> None:
        limit = self._client.last_rate_limit

        if limit is not None and limit.remaining is not None and limit.remaining <= RATE_LIMIT_RESERVE:
            raise GitHubRateLimitError(
                "GitHub rate limit nearly exhausted; stopped reading files."
            )

    async def get_file(
        self,
        owner: str,
        repo: str,
        path: str,
        ref: str,
        *,
        max_bytes: int,
        known_size: int = 0,
    ) -> FetchedFile:
        """Decoded text of one file; never downloads files over `max_bytes`."""

        if known_size and known_size > max_bytes:
            return FetchedFile(path, None, known_size, "too_large")

        self._check_rate_limit()

        try:
            data = await self._client.get(
                f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}"
                f"/contents/{quote(path, safe='/')}",
                params={"ref": ref},
            )
        except GitHubNotFoundError:
            return FetchedFile(path, None, 0, "not_found")

        if not isinstance(data, dict) or data.get("type") != "file":
            return FetchedFile(path, None, 0, "not_a_file")

        size = int(data.get("size") or 0)

        if size > max_bytes:
            return FetchedFile(path, None, size, "too_large")

        if data.get("encoding") != "base64" or not data.get("content"):
            return FetchedFile(path, None, size, "binary")

        raw = base64.b64decode(data["content"])

        if b"\x00" in raw[:8000]:
            return FetchedFile(path, None, size, "binary")

        return FetchedFile(path, raw.decode("utf-8", errors="replace"), size)
