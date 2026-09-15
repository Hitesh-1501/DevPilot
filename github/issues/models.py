from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from github.utils.pagination import PaginationInfo


@dataclass(frozen=True)
class IssuePage:
    """A page of GitHub issues with pagination metadata."""

    issues: list[dict[str, Any]]
    pagination: PaginationInfo


@dataclass(frozen=True)
class IssueSearchResult:
    """GitHub issue search response."""

    total_count: int
    incomplete_results: bool
    issues: list[dict[str, Any]]
    pagination: PaginationInfo


@dataclass(frozen=True)
class IssueCommentPage:
    """A page of comments on a GitHub issue."""

    comments: list[dict[str, Any]]
    pagination: PaginationInfo


@dataclass(frozen=True)
class IssueLabelPage:
    """A page of labels defined on a GitHub repository."""

    labels: list[dict[str, Any]]
    pagination: PaginationInfo


@dataclass(frozen=True)
class IssueMilestonePage:
    """A page of milestones defined on a GitHub repository."""

    milestones: list[dict[str, Any]]
    pagination: PaginationInfo
