from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from github.utils.pagination import PaginationInfo


@dataclass(frozen=True)
class RepositoryPage:
    """A page of GitHub repositories with pagination metadata."""

    repositories: list[dict[str, Any]]
    pagination: PaginationInfo


@dataclass(frozen=True)
class RepositorySearchResult:
    """GitHub repository search response."""

    total_count: int
    incomplete_results: bool
    repositories: list[dict[str, Any]]
    pagination: PaginationInfo


@dataclass(frozen=True)
class BranchPage:
    branches: list[dict[str, Any]]
    pagination: PaginationInfo


@dataclass(frozen=True)
class RepositoryPermissions:
    pull: bool
    push: bool
    admin: bool