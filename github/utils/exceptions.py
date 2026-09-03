from __future__ import annotations


class GitHubError(Exception):
    """Base exception for GitHub integration errors."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        response_data: object | None = None,
    ) -> None:
        super().__init__(message)

        self.message = message
        self.status_code = status_code
        self.response_data = response_data


class GitHubAuthenticationError(GitHubError):
    """GitHub authentication failed."""


class GitHubPermissionError(GitHubError):
    """GitHub denied access to a resource."""


class GitHubNotFoundError(GitHubError):
    """GitHub resource was not found."""


class GitHubValidationError(GitHubError):
    """GitHub rejected the request because of invalid data."""


class GitHubRateLimitError(GitHubError):
    """GitHub rate limit was exceeded."""


class GitHubServerError(GitHubError):
    """GitHub returned a server-side error."""


class GitHubConnectionError(GitHubError):
    """Unable to communicate with GitHub."""