"""Repository file-tree access (GitHub Git Trees API)."""

from dataclasses import dataclass
from urllib.parse import quote

from github.utils.client import GitHubClient

MAX_TREE_PATHS = 5000


@dataclass(frozen=True)
class TreeFile:
    path: str
    size: int = 0  # bytes, as reported by GitHub


class RepositoryTreeFetcher:
    def __init__(self, client: GitHubClient) -> None:
        self._client = client

    async def list_files(
        self,
        owner: str,
        repo: str,
        ref: str,
    ) -> tuple[list[TreeFile], bool]:
        """Files (path + size) on `ref`. Returns (files, truncated)."""

        data = await self._client.get(
            f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}"
            f"/git/trees/{quote(ref, safe='')}",
            params={"recursive": "1"},
        )

        files = [
            TreeFile(path=entry["path"], size=int(entry.get("size") or 0))
            for entry in data.get("tree", [])
            if entry.get("type") == "blob"
        ]

        truncated = bool(data.get("truncated")) or len(files) > MAX_TREE_PATHS

        return files[:MAX_TREE_PATHS], truncated

    async def list_paths(
        self,
        owner: str,
        repo: str,
        ref: str,
    ) -> tuple[list[str], bool]:
        """File paths on `ref`. Returns (paths, truncated)."""

        files, truncated = await self.list_files(owner, repo, ref)

        return [file.path for file in files], truncated
