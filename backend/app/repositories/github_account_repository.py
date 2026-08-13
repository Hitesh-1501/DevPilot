from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.github_account import GitHubAccount


class GitHubAccountRepository:
    """Database operations for GitHubAccount records."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_github_id(
        self,
        github_id: int,
    ) -> GitHubAccount | None:
        result = await self.db.execute(
            select(GitHubAccount).where(
                GitHubAccount.github_id == github_id
            )
        )
        return result.scalar_one_or_none()

    async def get_by_user_id(
        self,
        user_id: uuid.UUID,
    ) -> GitHubAccount | None:
        result = await self.db.execute(
            select(GitHubAccount).where(
                GitHubAccount.user_id == user_id
            )
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        user_id: uuid.UUID,
        github_id: int,
        github_username: str,
        access_token: str,
        avatar_url: str | None = None,
    ) -> GitHubAccount:
        account = GitHubAccount(
            user_id=user_id,
            github_id=github_id,
            github_username=github_username,
            access_token=access_token,
            avatar_url=avatar_url,
        )

        self.db.add(account)
        await self.db.flush()
        await self.db.refresh(account)

        return account

    async def update(
        self,
        account: GitHubAccount,
        *,
        github_username: str | None = None,
        access_token: str | None = None,
        avatar_url: str | None = None,
    ) -> GitHubAccount:
        if github_username is not None:
            account.github_username = github_username

        if access_token is not None:
            account.access_token = access_token

        if avatar_url is not None:
            account.avatar_url = avatar_url

        await self.db.flush()
        await self.db.refresh(account)

        return account

    async def delete(
        self,
        account: GitHubAccount,
    ) -> None:
        await self.db.delete(account)
        await self.db.flush()
