from __future__ import annotations

import base64
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

from github.branches import BranchManager
from github.utils.client import GitHubClient
from github.utils.exceptions import GitHubConnectionError, GitHubPermissionError, GitHubValidationError


class PublicationUncertainError(Exception):
    def __init__(self, stage: str) -> None:
        super().__init__(f"GitHub response was lost during {stage}; remote reconciliation is required.")
        self.stage = stage


@dataclass(frozen=True)
class PublishFile:
    path: str
    content: str | None


class GitHubPublisher:
    """Materialize already-validated files through GitHub's Git Data API."""

    def __init__(self, client: GitHubClient) -> None:
        self.client = client
        self.branches = BranchManager(client)

    @staticmethod
    def _repo_path(owner: str, repo: str) -> str:
        return f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}"

    async def verify_readiness(
        self, owner: str, repo: str, *, base_branch: str, base_sha: str, head_branch: str
    ) -> None:
        BranchManager.validate_target_branch(head_branch, base_branch)
        metadata = await self.client.get(self._repo_path(owner, repo))
        if not isinstance(metadata, dict) or metadata.get("default_branch") != base_branch:
            raise GitHubValidationError("Repository default branch changed; publication approval is stale.")
        permissions = metadata.get("permissions") or {}
        if not any(permissions.get(key) is True for key in ("push", "maintain", "admin")):
            raise GitHubPermissionError("GitHub contents write permission is required for publication.")
        current = await self.branches.get_ref_sha(owner, repo, base_branch)
        if current != base_sha:
            raise GitHubValidationError("Repository base revision changed; regenerate and review the workflow.")

    async def publish_commit(
        self,
        owner: str,
        repo: str,
        *,
        base_branch: str,
        base_sha: str,
        head_branch: str,
        message: str,
        files: list[PublishFile],
    ) -> dict[str, str]:
        await self.verify_readiness(
            owner, repo, base_branch=base_branch, base_sha=base_sha, head_branch=head_branch
        )
        repo_path = self._repo_path(owner, repo)
        base_commit = await self.client.get(f"{repo_path}/git/commits/{quote(base_sha, safe='')}")
        base_tree_sha = (base_commit.get("tree") or {}).get("sha") if isinstance(base_commit, dict) else None
        if not isinstance(base_tree_sha, str) or not base_tree_sha:
            raise GitHubValidationError("GitHub did not return the pinned base tree SHA.")
        tree_entries: list[dict[str, Any]] = []
        for item in files:
            if item.content is None:
                tree_entries.append({"path": item.path, "mode": "100644", "type": "blob", "sha": None})
                continue
            try:
                blob = await self.client.post(
                    f"{repo_path}/git/blobs",
                    json={"content": base64.b64encode(item.content.encode("utf-8")).decode("ascii"), "encoding": "base64"},
                )
            except GitHubConnectionError as error:
                raise PublicationUncertainError("blob creation") from error
            sha = blob.get("sha") if isinstance(blob, dict) else None
            if not isinstance(sha, str) or not sha:
                raise GitHubValidationError("GitHub did not return a blob SHA.")
            tree_entries.append({"path": item.path, "mode": "100644", "type": "blob", "sha": sha})

        try:
            tree = await self.client.post(
                f"{repo_path}/git/trees", json={"base_tree": base_tree_sha, "tree": tree_entries}
            )
        except GitHubConnectionError as error:
            raise PublicationUncertainError("tree creation") from error
        tree_sha = tree.get("sha") if isinstance(tree, dict) else None
        if not isinstance(tree_sha, str) or not tree_sha:
            raise GitHubValidationError("GitHub did not return a tree SHA.")

        try:
            commit = await self.client.post(
                f"{repo_path}/git/commits",
                json={"message": message, "tree": tree_sha, "parents": [base_sha]},
            )
        except GitHubConnectionError as error:
            raise PublicationUncertainError("commit creation") from error
        commit_sha = commit.get("sha") if isinstance(commit, dict) else None
        if not isinstance(commit_sha, str) or not commit_sha:
            raise GitHubValidationError("GitHub did not return a commit SHA.")

        existing = await self.branches.get_branch(owner, repo, head_branch)
        if existing is None:
            try:
                await self.client.post(
                    f"{repo_path}/git/refs", json={"ref": f"refs/heads/{head_branch}", "sha": commit_sha}
                )
            except GitHubConnectionError:
                pass
        else:
            if existing.get("protected") is True:
                raise GitHubValidationError("The publication branch is protected.")
            current_head = (existing.get("commit") or {}).get("sha")
            if current_head not in {base_sha, commit_sha}:
                raise GitHubValidationError("Publication branch changed remotely; manual reconciliation is required.")
            if current_head != commit_sha:
                try:
                    await self.client.patch(
                        f"{repo_path}/git/refs/heads/{quote(head_branch, safe='')}",
                        json={"sha": commit_sha, "force": False},
                    )
                except GitHubConnectionError:
                    pass

        verified = await self.branches.get_branch(owner, repo, head_branch)
        verified_sha = (verified.get("commit") or {}).get("sha") if verified else None
        if verified_sha != commit_sha:
            raise PublicationUncertainError("branch update")
        verified_commit = await self.client.get(
            f"{repo_path}/git/commits/{quote(commit_sha, safe='')}"
        )
        verified_tree = (verified_commit.get("tree") or {}).get("sha") if isinstance(verified_commit, dict) else None
        verified_parents = [item.get("sha") for item in (verified_commit.get("parents") or [])] if isinstance(verified_commit, dict) else []
        if verified_tree != tree_sha or base_sha not in verified_parents:
            raise GitHubValidationError("GitHub commit verification did not match the approved tree and base revision.")
        return {"commit_sha": commit_sha, "branch_sha": verified_sha}

    async def create_pull_request(
        self,
        owner: str,
        repo: str,
        *,
        head_branch: str,
        base_branch: str,
        title: str,
        body: str,
    ) -> dict[str, Any]:
        repo_path = self._repo_path(owner, repo)

        async def find_existing() -> dict[str, Any] | None:
            result = await self.client.get(
                f"{repo_path}/pulls",
                params={"state": "open", "head": f"{owner}:{head_branch}", "base": base_branch, "per_page": 10},
            )
            return result[0] if isinstance(result, list) and result else None

        existing = await find_existing()
        if existing is None:
            try:
                existing = await self.client.post(
                    f"{repo_path}/pulls",
                    json={"title": title, "body": body, "head": head_branch, "base": base_branch},
                )
            except GitHubConnectionError:
                existing = await find_existing()
                if existing is None:
                    raise PublicationUncertainError("pull request creation")

        number = existing.get("number") if isinstance(existing, dict) else None
        url = existing.get("html_url") if isinstance(existing, dict) else None
        if not isinstance(number, int) or not isinstance(url, str) or not url.startswith("https://github.com/"):
            raise GitHubValidationError("GitHub did not return a verifiable pull request.")
        return {"pr_number": number, "pr_url": url}

