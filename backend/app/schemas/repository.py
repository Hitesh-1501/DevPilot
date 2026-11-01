from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RepositoryResponse(BaseModel):
    """A single synced repository, as stored by DevPilot."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    github_id: int
    name: str
    full_name: str
    description: str | None
    owner: str
    visibility: str
    default_branch: str
    html_url: str
    language: str | None
    github_updated_at: datetime | None
    availability_status: str = "available"
    last_access_verified_at: datetime | None = None
    unavailable_at: datetime | None = None


class RepositoryPaginationMeta(BaseModel):
    """Offset-based pagination metadata for DB-backed repository lists."""

    page: int
    per_page: int
    total_count: int
    total_pages: int
    has_next: bool
    has_previous: bool


class RepositoryListResponse(BaseModel):
    """A page of synced repositories for the caller's GitHub account."""

    repositories: list[RepositoryResponse]
    pagination: RepositoryPaginationMeta


class RepositorySyncSummaryResponse(BaseModel):
    """Result of a full repository synchronization run."""

    synced_count: int
    pages_fetched: int
    status: str
    complete: bool
    next_page: int | None = None
    unavailable_count: int = 0
    completed_at: datetime
