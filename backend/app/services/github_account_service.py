from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.github_account_repository import (
    GitHubAccountRepository,
)
from app.repositories.user_repository import UserRepository
from app.schemas.github import GitHubUser
from app.core.exceptions import AppException
from app.security.github_token_cipher import GitHubTokenCipher


class GitHubAccountService:
    """Synchronize GitHub accounts with DevPilot users."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.github_repository = GitHubAccountRepository(db)


    async def synchronize(
    self,
    github_user: GitHubUser,
    access_token: str,
    email: str,
    granted_scopes: list[str] | None = None,
    ) -> User:
        """Find or create the DevPilot user and GitHub account."""

        scopes = sorted(set(granted_scopes or []))
        connection_status = "private_authorized" if "repo" in scopes else "identity_only"

        # 1. Check whether this GitHub account already exists.
        github_account = (
            await self.github_repository.get_by_github_id(
                github_user.id
            )
        )

        # 2. Existing GitHub account.
        if github_account is not None:
            user = await UserRepository.get_by_id(
                self.db,
                github_account.user_id,
            )

            if user is None:
                raise AppException(
                    message="GitHub account is linked to an invalid user.",
                    status_code=409,
                    code="GITHUB_ACCOUNT_ORPHANED",
                )

            # A normal sign-in requests identity scopes only. Do not let that
            # replace a separately authorized private-repository credential.
            # Private access is changed only by the explicit authorization flow.
            if (
                github_account.connection_status == "private_authorized"
                and "repo" not in scopes
            ):
                await self.github_repository.update(
                    github_account,
                    github_username=github_user.login,
                    avatar_url=github_user.avatar_url,
                )
            else:
                encrypted = GitHubTokenCipher.from_settings().encrypt(access_token)
                await self.github_repository.update(
                    github_account,
                    github_username=github_user.login,
                    access_token_ciphertext=encrypted.ciphertext,
                    access_token_nonce=encrypted.nonce,
                    access_token_key_id=encrypted.key_id,
                    granted_scopes=scopes,
                    connection_status=connection_status,
                    avatar_url=github_user.avatar_url,
                )

            return await UserRepository.update_last_login(
                self.db,
                user,
                datetime.now(timezone.utc),
            )

        # 3. GitHub account doesn't exist.
        # Find an existing DevPilot user using GitHub email.
        user = await UserRepository.get_by_email(
            self.db,
            email,
        )

        # 4. Create a new DevPilot user if necessary.
        if user is None:

            # Check whether GitHub username is already taken.
            existing_username_user = (
                await UserRepository.get_by_username(
                    self.db,
                    github_user.login,
                )
            )

            if existing_username_user is not None:
                raise AppException(
                    message="GitHub username is already in use.",
                    status_code=409,
                    code="USERNAME_ALREADY_EXISTS",
                )

            user = await UserRepository.create(
                self.db,
                email=email,
                username=github_user.login,
                avatar_url=github_user.avatar_url,
            )

        # 5. Create the GitHub account linked to the user.
        encrypted = GitHubTokenCipher.from_settings().encrypt(access_token)
        await self.github_repository.create(
            user_id=user.id,
            github_id=github_user.id,
            github_username=github_user.login,
            access_token_ciphertext=encrypted.ciphertext,
            access_token_nonce=encrypted.nonce,
            access_token_key_id=encrypted.key_id,
            granted_scopes=scopes,
            connection_status=connection_status,
            avatar_url=github_user.avatar_url,
        )

        # 6. Update last login.
        return await UserRepository.update_last_login(
            self.db,
            user,
            datetime.now(timezone.utc),
        )
