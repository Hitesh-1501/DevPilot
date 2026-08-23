from __future__ import annotations

from dataclasses import dataclass
from httpx import Headers


@dataclass(frozen=True)
class GitHubRateLimit:
    """Rate-limit information returned by GitHub."""

    limit: int | None
    remaining: int | None
    used: int | None
    reset: int | None
    resource: str | None

    @classmethod
    def from_headers(
        cls,
        headers: Headers,
    ) -> GitHubRateLimit:
        return cls(
            limit=_get_int_header(headers, "x-ratelimit-limit"),
            remaining=_get_int_header(headers, "x-ratelimit-remaining"),
            used=_get_int_header(headers, "x-ratelimit-used"),
            reset=_get_int_header(headers, "x-ratelimit-reset"),
            resource=_get_header(headers, "x-ratelimit-resource"),
        )


def _get_header(
    headers: Headers,
    name: str,
) -> str | None:
    value = headers.get(name)

    if value is None:
        return None

    return str(value)


def _get_int_header(
    headers: Headers,
    name: str,
) -> int | None:
    value = _get_header(headers, name)

    if value is None:
        return None

    try:
        return int(value)
    except ValueError:
        return None