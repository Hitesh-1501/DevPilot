from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.github_account_repository import (
    GitHubAccountRepository,
)
from app.repositories.user_repository import UserRepository
from app.schemas.github import GitHubUser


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
    ) -> User:
        """Find or create the DevPilot user and GitHub account."""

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
                raise ValueError(
                    "GitHub account is linked to a missing user."
                )

            await self.github_repository.update(
                github_account,
                github_username=github_user.login,
                access_token=access_token,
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
            user = await UserRepository.create(
                self.db,
                email=email,
                username=github_user.login,
                avatar_url=github_user.avatar_url,
            )

        # 5. Create the GitHub account linked to the user.
        await self.github_repository.create(
            user_id=user.id,
            github_id=github_user.id,
            github_username=github_user.login,
            access_token=access_token,
            avatar_url=github_user.avatar_url,
        )

        # 6. Update last login.
        return await UserRepository.update_last_login(
            self.db,
            user,
            datetime.now(timezone.utc),
        )