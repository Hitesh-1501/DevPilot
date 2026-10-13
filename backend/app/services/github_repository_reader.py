from __future__ import annotations

from ai.agents.repository_analyzer.limits import MAX_FILE_BYTES
from ai.context.issue_context import RepositoryContext
from ai.tools.repository_source import (
    FileContent,
    RepositoryRateLimited,
    RepositorySourceError,
    RepositoryTree,
    TreeEntry,
)
from github.repositories.contents import RepositoryContentFetcher
from github.repositories.tree import RepositoryTreeFetcher
from github.utils.client import GitHubClient
from github.utils.exceptions import GitHubError, GitHubRateLimitError


class GitHubRepositorySource:
    """Read-only RepositorySource backed by the existing GitHubClient."""

    def __init__(self, client: GitHubClient, source_ref: str | None = None) -> None:
        self._client = client
        self._source_ref = source_ref
        self._trees = RepositoryTreeFetcher(client)
        self._contents = RepositoryContentFetcher(client)
        self._sizes: dict[str, int] = {}
        self.read_files: dict[str, str] = {}

    async def load_tree(self, repository: RepositoryContext) -> RepositoryTree:
        try:
            files, truncated = await self._trees.list_files(
                repository.owner, repository.name, self._source_ref or repository.default_branch
            )
        except GitHubRateLimitError as error:
            raise RepositoryRateLimited(str(error)) from error
        except GitHubError as error:
            raise RepositorySourceError(error.message) from error

        self._sizes = {file.path: file.size for file in files}

        return RepositoryTree(
            entries=[TreeEntry(file.path, file.size) for file in files],
            truncated=truncated,
        )

    async def load_file(
        self,
        repository: RepositoryContext,
        path: str,
    ) -> FileContent:
        try:
            fetched = await self._contents.get_file(
                repository.owner,
                repository.name,
                path,
                self._source_ref or repository.default_branch,
                max_bytes=MAX_FILE_BYTES,
                known_size=self._sizes.get(path, 0),
            )
        except GitHubRateLimitError as error:
            raise RepositoryRateLimited(str(error)) from error
        except GitHubError as error:
            raise RepositorySourceError(error.message) from error

        result = FileContent(
            path=fetched.path,
            text=fetched.text,
            size=fetched.size,
            skipped_reason=fetched.skipped_reason,
        )
        if result.text is not None:
            self.read_files[result.path] = result.text
        return result

    async def close(self) -> None:
        await self._client.close()
