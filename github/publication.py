from __future__ import annotations

import base64
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

from github.branches import BranchManager, GitHubBranchProtectionError
from github.utils.client import GitHubClient
from github.utils.exceptions import (
    GitHubConnectionError,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubValidationError,
)


class PublicationUncertainError(Exception):
    def __init__(self, stage: str) -> None:
        super().__init__(f"GitHub response was lost during {stage}; remote reconciliation is required.")
        self.stage = stage


class PublicationSourceChangedError(GitHubValidationError):
    """The approved source snapshot no longer matches the remote base."""


class PublicationBranchMismatchError(GitHubValidationError):
    """The saved publication branch no longer points at the verified commit."""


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
        if not isinstance(metadata, dict):
            raise GitHubValidationError("GitHub did not return repository metadata.")
        permissions = metadata.get("permissions") or {}
        if not any(permissions.get(key) is True for key in ("push", "maintain", "admin")):
            raise GitHubPermissionError("GitHub contents write permission is required for publication.")
        current = await self.branches.get_ref_sha(owner, repo, base_branch)
        if current != base_sha:
            raise PublicationSourceChangedError(
                "Repository base revision changed; regenerate and review the workflow."
            )

    async def verify_prepare_readiness(
        self, owner: str, repo: str, *, base_branch: str, base_sha: str, head_branch: str
    ) -> None:
        """Verify write access and a vacant publication target before approval."""

        await self.verify_readiness(
            owner,
            repo,
            base_branch=base_branch,
            base_sha=base_sha,
            head_branch=head_branch,
        )
        if await self.branches.get_branch(owner, repo, head_branch) is not None:
            raise GitHubValidationError(
                "The proposed publication branch already exists; choose a clean isolated branch."
            )

    async def verify_pr_readiness(
        self,
        owner: str,
        repo: str,
        *,
        base_branch: str,
        base_sha: str,
        head_branch: str,
        commit_sha: str,
    ) -> None:
        """Recheck the exact saved commit and current write access before PR creation."""

        await self.verify_readiness(
            owner,
            repo,
            base_branch=base_branch,
            base_sha=base_sha,
            head_branch=head_branch,
        )
        branch = await self.branches.get_branch(owner, repo, head_branch)
        if branch is None:
            raise PublicationBranchMismatchError(
                "The verified publication branch is no longer available."
            )
        if branch.get("protected") is True:
            raise GitHubBranchProtectionError(
                "The publication branch is protected."
            )
        remote_sha = (branch.get("commit") or {}).get("sha")
        if remote_sha != commit_sha:
            raise PublicationBranchMismatchError(
                "The publication branch no longer matches the verified commit."
            )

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
        if await self.branches.get_branch(owner, repo, head_branch) is not None:
            raise GitHubValidationError(
                "The approved publication branch already exists; reconcile or prepare a new publication."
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
                raise GitHubBranchProtectionError("The publication branch is protected.")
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

    async def reconcile_publication(
        self,
        owner: str,
        repo: str,
        *,
        base_branch: str,
        base_sha: str,
        head_branch: str,
        message: str,
        files: list[PublishFile],
    ) -> dict[str, Any]:
        """Read remote state and accept it only when it exactly matches the approved intent."""
        BranchManager.validate_target_branch(head_branch, base_branch)
        repo_path = self._repo_path(owner, repo)
        metadata = await self.client.get(repo_path)
        if not isinstance(metadata, dict):
            raise GitHubValidationError("GitHub did not return repository metadata.")
        permissions = metadata.get("permissions") or {}
        if not any(permissions.get(key) is True for key in ("push", "maintain", "admin")):
            raise GitHubPermissionError("GitHub contents write permission is required for reconciliation.")

        branch = await self.branches.get_branch(owner, repo, head_branch)
        if branch is None:
            return {"status": "unresolved", "reason": "The approved remote branch does not exist."}
        if not isinstance(branch, dict):
            raise GitHubValidationError("GitHub returned invalid publication branch metadata.")
        if branch.get("protected") is True:
            raise GitHubValidationError("The publication branch is protected.")
        commit_sha = (branch.get("commit") or {}).get("sha")
        if not isinstance(commit_sha, str) or not commit_sha:
            raise GitHubValidationError("GitHub did not return the publication branch head.")

        commit = await self.client.get(f"{repo_path}/git/commits/{quote(commit_sha, safe='')}")
        parents = [item.get("sha") for item in (commit.get("parents") or [])] if isinstance(commit, dict) else []
        commit_message = commit.get("message") if isinstance(commit, dict) else None
        if parents != [base_sha] or commit_message != message:
            raise GitHubValidationError("Remote commit parent or message does not match the approved publication.")

        comparison = await self.client.get(
            f"{repo_path}/compare/{quote(base_sha, safe='')}...{quote(commit_sha, safe='')}"
        )
        changed = comparison.get("files") if isinstance(comparison, dict) else None
        expected_paths = {item.path for item in files}
        remote_paths = {
            item.get("filename") for item in changed or [] if isinstance(item, dict) and isinstance(item.get("filename"), str)
        }
        if not isinstance(changed, list) or remote_paths != expected_paths:
            raise GitHubValidationError("Remote commit file scope does not match the approved publication.")

        for item in files:
            endpoint = f"{repo_path}/contents/{quote(item.path, safe='/')}"
            if item.content is None:
                try:
                    await self.client.get(endpoint, params={"ref": commit_sha})
                except GitHubNotFoundError:
                    continue
                raise GitHubValidationError(f"Remote commit did not delete approved path '{item.path}'.")
            remote = await self.client.get(endpoint, params={"ref": commit_sha})
            encoded = remote.get("content") if isinstance(remote, dict) else None
            encoding = remote.get("encoding") if isinstance(remote, dict) else None
            if encoding != "base64" or not isinstance(encoded, str):
                raise GitHubValidationError(f"GitHub did not return verifiable content for '{item.path}'.")
            try:
                content = base64.b64decode("".join(encoded.split()), validate=True).decode("utf-8")
            except (ValueError, UnicodeDecodeError) as error:
                raise GitHubValidationError(f"GitHub returned invalid content for '{item.path}'.") from error
            if content != item.content:
                raise GitHubValidationError(f"Remote content for '{item.path}' does not match the approved proposal.")

        pulls = await self.client.get(
            f"{repo_path}/pulls",
            params={"state": "open", "head": f"{owner}:{head_branch}", "base": base_branch, "per_page": 10},
        )
        pull = pulls[0] if isinstance(pulls, list) and pulls else None
        if pull is None:
            return {"status": "changes_committed", "commit_sha": commit_sha, "branch_sha": commit_sha}
        if not isinstance(pull, dict):
            raise GitHubValidationError("GitHub returned invalid pull request metadata.")
        pr_number = pull.get("number")
        pr_url = pull.get("html_url")
        pr_head = (pull.get("head") or {}).get("sha")
        pr_base = (pull.get("base") or {}).get("ref")
        if (
            not isinstance(pr_number, int)
            or not isinstance(pr_url, str)
            or not pr_url.startswith("https://github.com/")
            or pr_head != commit_sha
            or pr_base != base_branch
        ):
            raise GitHubValidationError("Remote pull request does not match the verified publication branch.")
        return {
            "status": "pr_created", "commit_sha": commit_sha, "branch_sha": commit_sha,
            "pr_number": pr_number, "pr_url": pr_url,
        }

