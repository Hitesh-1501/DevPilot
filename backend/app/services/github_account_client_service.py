from github.utils.client import GitHubClient
from app.models.github_account import GitHubAccount


class GitHubAccountClientService:
    """Create GitHub API clients from stored GitHub accounts."""

    @staticmethod
    def create_client(
        github_account: GitHubAccount,
    ) -> GitHubClient:
        """Create an authenticated GitHubClient from a stored account."""

        return GitHubClient(
            github_account.access_token,
        )