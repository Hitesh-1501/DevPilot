from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AppException
from app.models.github_account import GitHubAccount
from app.models.private_ai_authorization import PrivateAIDataAuthorization
from app.models.repository import Repository
from app.models.user import User
from app.repositories.private_ai_authorization_repository import PrivateAIDataAuthorizationRepository

PRIVATE_AI_DATA_CATEGORIES = [
    "issue title and body",
    "issue comments",
    "repository metadata",
    "repository paths and authorized source excerpts",
    "saved analysis and plan evidence",
]


def configured_ai_provider_identifier() -> str:
    return f"gemini:{settings.GEMINI_MODEL}" if settings.GEMINI_API_KEY else "mock:deterministic"


def configured_ai_provider_is_external() -> bool:
    return bool(settings.GEMINI_API_KEY)


class PrivateAIDataAuthorizationService:
    def __init__(self, db: AsyncSession) -> None:
        self.repository = PrivateAIDataAuthorizationRepository(db)

    async def latest(
        self, user: User, account: GitHubAccount, repository: Repository
    ) -> PrivateAIDataAuthorization | None:
        if repository.visibility.lower() != "private" or not configured_ai_provider_is_external():
            return None
        return await self.repository.get_latest_bound(
            user_id=user.id,
            github_account_id=account.id,
            repository_id=repository.id,
            provider_identifier=configured_ai_provider_identifier(),
        )

    async def authorize(
        self, user: User, account: GitHubAccount, repository: Repository, *, accepted: bool
    ) -> PrivateAIDataAuthorization:
        if repository.visibility.lower() != "private" or not configured_ai_provider_is_external():
            raise AppException("Private-data disclosure is not required for this repository.", 409, "PRIVATE_AI_DISCLOSURE_NOT_REQUIRED")
        if not accepted:
            raise AppException("Explicit acceptance is required before private content can be submitted.", 422, "PRIVATE_AI_DISCLOSURE_REQUIRED")
        # Serialize acceptance for this repository so rapid/replayed clicks
        # converge on one record without relying on frontend button state.
        await self.repository.db.refresh(repository, with_for_update=True)
        existing = await self.latest(user, account, repository)
        if existing is not None:
            return existing
        return await self.repository.create(
            user_id=user.id,
            github_account_id=account.id,
            repository_id=repository.id,
            repository_visibility=repository.visibility,
            provider_identifier=configured_ai_provider_identifier(),
            data_categories=PRIVATE_AI_DATA_CATEGORIES,
        )

    async def require(
        self,
        authorization_id: uuid.UUID | None,
        user: User,
        account: GitHubAccount,
        repository: Repository,
    ) -> PrivateAIDataAuthorization | None:
        if repository.visibility.lower() != "private" or not configured_ai_provider_is_external():
            return None
        if authorization_id is None:
            raise AppException(
                "Review and accept the private AI data disclosure before running this action.",
                428,
                "PRIVATE_AI_DISCLOSURE_REQUIRED",
            )
        record = await self.repository.get_bound(
            authorization_id,
            user_id=user.id,
            github_account_id=account.id,
            repository_id=repository.id,
        )
        if record is None or record.provider_identifier != configured_ai_provider_identifier():
            raise AppException(
                "The private AI authorization is not valid for this account, repository, or provider.",
                403,
                "PRIVATE_AI_AUTHORIZATION_INVALID",
            )
        return record
