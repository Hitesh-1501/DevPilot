from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import CurrentUser, get_db
from app.core.exceptions import AppException
from app.repositories.github_account_repository import (
    GitHubAccountRepository,
)
from app.services.github_account_client_service import (
    GitHubAccountClientService,
)
from github.repositories.fetcher import RepositoryFetcher


router = APIRouter(
    prefix="/github",
    tags=["GitHub"],
)


@router.get(
    "/repositories",
    summary="List repositories accessible to the authenticated GitHub account",
)
async def list_github_repositories(
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=30, ge=1, le=100),
):
    """Return repositories accessible to the current user's GitHub account."""

    github_account_repository = GitHubAccountRepository(db)

    github_account = await github_account_repository.get_by_user_id(
        current_user.id
    )

    if github_account is None:
        raise AppException(
            message="GitHub account is not connected.",
            status_code=404,
            code="GITHUB_ACCOUNT_NOT_CONNECTED",
        )

    github_client = GitHubAccountClientService.create_client(
        github_account
    )

    try:
        fetcher = RepositoryFetcher(github_client)

        result = await fetcher.list_user_repositories(
            page=page,
            per_page=per_page,
        )

        return {
            "repositories": result.repositories,
            "pagination": {
                "has_next": result.pagination.has_next,
                "has_previous": result.pagination.has_previous,
                "next": result.pagination.next,
                "previous": result.pagination.prev,
                "first": result.pagination.first,
                "last": result.pagination.last,
            },
        }

    finally:
        await github_client.close()