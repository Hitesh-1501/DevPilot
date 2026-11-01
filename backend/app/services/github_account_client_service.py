from github.utils.client import GitHubClient
from app.models.github_account import GitHubAccount
from app.core.config import settings
from app.security.github_token_cipher import GitHubTokenCipher, GitHubTokenEncryptionError


class GitHubAccountClientService:
    """Create GitHub API clients from stored GitHub accounts."""

    @staticmethod
    def create_client(
        github_account: GitHubAccount,
    ) -> GitHubClient:
        """Create an authenticated GitHubClient from a stored account."""

        if (
            github_account.access_token_ciphertext
            and github_account.access_token_nonce
            and github_account.access_token_key_id
        ):
            token = GitHubTokenCipher.from_settings().decrypt(
                ciphertext=github_account.access_token_ciphertext,
                nonce=github_account.access_token_nonce,
                key_id=github_account.access_token_key_id,
            )
            return GitHubClient(token)

        if settings.GITHUB_ALLOW_LEGACY_PLAINTEXT_TOKENS and github_account.access_token:
            return GitHubClient(github_account.access_token)

        if github_account.access_token:
            raise GitHubTokenEncryptionError(
                "This legacy GitHub connection must be securely migrated or reconnected before repository access.",
                code="GITHUB_CREDENTIAL_MIGRATION_REQUIRED",
                status_code=409,
            )

        raise GitHubTokenEncryptionError(
            "This GitHub connection has no usable credential. Reconnect GitHub before repository access.",
            code="GITHUB_REAUTHORIZATION_REQUIRED",
            status_code=409,
        )
