"""Provider-neutral repository access used by the Repository Analyzer.

The AI package never imports GitHub code. Backend wires a concrete
source (see backend/app/services/github_repository_reader.py).
"""

from dataclasses import dataclass, field
from typing import Protocol

from ai.context.issue_context import RepositoryContext


class RepositorySourceError(Exception):
    """The repository could not be read."""


class RepositoryRateLimited(RepositorySourceError):
    """The provider's rate limit was hit (or nearly exhausted)."""


@dataclass(frozen=True)
class TreeEntry:
    path: str
    size: int = 0  # bytes; 0 = unknown


@dataclass(frozen=True)
class RepositoryTree:
    entries: list[TreeEntry] = field(default_factory=list)
    truncated: bool = False

    @property
    def paths(self) -> list[str]:
        return [entry.path for entry in self.entries]


@dataclass(frozen=True)
class FileContent:
    path: str
    text: str | None
    size: int = 0
    skipped_reason: str | None = None  # too_large | binary | not_found ...


class RepositorySource(Protocol):
    async def load_tree(self, repository: RepositoryContext) -> RepositoryTree: ...

    async def load_file(
        self, repository: RepositoryContext, path: str
    ) -> FileContent: ...
