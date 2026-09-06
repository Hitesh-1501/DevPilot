from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class IssueResponse(BaseModel):
    """A single synced issue, as stored by DevPilot."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    repository_id: uuid.UUID
    github_id: int
    number: int
    title: str
    body: str | None
    state: str
    html_url: str
    labels: list[str]
    author_login: str | None
    assignee_login: str | None
    comments_count: int
    github_created_at: datetime | None
    github_updated_at: datetime | None
    closed_at: datetime | None
    synced_at: datetime


class IssuePaginationMeta(BaseModel):
    """Offset-based pagination metadata for DB-backed issue lists."""

    page: int
    per_page: int
    total_count: int
    total_pages: int
    has_next: bool
    has_previous: bool


class IssueListResponse(BaseModel):
    """A page of synced issues for a repository."""

    issues: list[IssueResponse]
    pagination: IssuePaginationMeta


class IssueSyncSummaryResponse(BaseModel):
    """Result of a full issue synchronization run for a repository."""

    repository_id: uuid.UUID
    synced_count: int
    pages_fetched: int


class IssueCommentResponse(BaseModel):
    """A single comment on an issue, read live from GitHub."""

    id: int
    body: str | None
    author_login: str | None
    html_url: str | None
    created_at: str | None
    updated_at: str | None


class GitHubPaginationMeta(BaseModel):
    """Link-header-based pagination metadata for live GitHub reads."""

    has_next: bool
    has_previous: bool
    next: str | None = None
    previous: str | None = None
    first: str | None = None
    last: str | None = None


class IssueCommentListResponse(BaseModel):
    """A page of comments read live from GitHub."""

    comments: list[IssueCommentResponse]
    pagination: GitHubPaginationMeta
