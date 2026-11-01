from fastapi import Request
import pytest

from app.core.exception_handlers import github_exception_handler
from github.utils.exceptions import (
    GitHubAuthenticationError,
    GitHubConnectionError,
    GitHubPermissionError,
    GitHubRateLimitError,
)


def _request() -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/api/v1/github/repositories/id/branches",
            "headers": [],
            "query_string": b"",
            "server": ("test", 80),
            "client": ("test", 1),
            "scheme": "http",
        }
    )


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (GitHubAuthenticationError("revoked synthetic token"), 502, "GITHUB_AUTHENTICATION_FAILED"),
        (GitHubPermissionError("raw provider message"), 403, "GITHUB_PERMISSION_DENIED"),
        (GitHubRateLimitError("raw provider message"), 429, "GITHUB_RATE_LIMITED"),
        (GitHubConnectionError("raw provider message"), 503, "GITHUB_UNAVAILABLE"),
    ],
)
@pytest.mark.asyncio
async def test_github_errors_are_safe_and_actionable(error, status, code):
    response = await github_exception_handler(_request(), error)

    assert response.status_code == status
    assert code.encode() in response.body
    assert b"raw provider message" not in response.body
