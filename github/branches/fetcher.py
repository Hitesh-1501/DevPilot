from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote

from github.utils.client import GitHubClient
from github.utils.exceptions import GitHubError, GitHubNotFoundError, GitHubPermissionError, GitHubValidationError

FORBIDDEN_TARGET_BRANCHES = {"main", "master", "develop", "dev", "production", "prod"}


class GitHubBranchProtectionError(GitHubError):
    pass


class BranchManager:
    """Creates and verifies a remote task branch from an exact source SHA."""

    def __init__(self, client: GitHubClient) -> None:
        self._client = client

    @staticmethod
    def sanitize_branch_component(value: str) -> str:
        cleaned = re.sub(r"[^A-Za-z0-9_-]", "-", value.strip())
        cleaned = re.sub(r"-+", "-", cleaned).strip("-_")
        if not cleaned:
            raise GitHubValidationError("Task ID cannot form a safe branch name.")
        return cleaned[:60]

    @classmethod
    def build_isolated_branch_name(cls, issue_number: int, task_id: str | None = None) -> str:
        suffix = f"-{cls.sanitize_branch_component(task_id)}" if task_id else ""
        return f"devpilot/issue-{issue_number}{suffix}"

    @staticmethod
    def validate_target_branch(branch_name: str, default_branch: str | None = None) -> None:
        normalized = branch_name.strip().lower()
        if normalized in FORBIDDEN_TARGET_BRANCHES or (default_branch and normalized == default_branch.lower()):
            raise GitHubBranchProtectionError(
                f"Target branch '{branch_name}' is a protected/default branch."
            )
        if not normalized.startswith("devpilot/"):
            raise GitHubBranchProtectionError("Coding branches must use the devpilot/ namespace.")

    async def get_branch(self, owner: str, repo: str, branch_name: str) -> dict[str, Any] | None:
        endpoint = f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}/branches/{quote(branch_name, safe='')}"
        try:
            data = await self._client.get(endpoint)
        except GitHubNotFoundError:
            return None
        return data if isinstance(data, dict) else None

    async def get_ref_sha(self, owner: str, repo: str, ref_name: str) -> str:
        clean_ref = ref_name.removeprefix("refs/").removeprefix("heads/")
        data = await self._client.get(
            f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}/git/ref/heads/{quote(clean_ref, safe='')}"
        )
        sha = data.get("object", {}).get("sha") if isinstance(data, dict) else None
        if not isinstance(sha, str) or not sha:
            raise GitHubValidationError(f"Could not resolve source SHA for '{ref_name}'.")
        return sha

    async def ensure_isolated_branch(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        task_id: str,
        *,
        expected_default_branch: str,
        source_sha: str,
    ) -> dict[str, Any]:
        repo_path = f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}"
        metadata = await self._client.get(repo_path)
        actual_default = metadata.get("default_branch") if isinstance(metadata, dict) else None
        permissions = metadata.get("permissions", {}) if isinstance(metadata, dict) else {}
        if actual_default != expected_default_branch:
            raise GitHubValidationError("Repository default branch changed; restart repository analysis.")
        if not any(permissions.get(name) is True for name in ("push", "maintain", "admin")):
            raise GitHubPermissionError("GitHub contents write permission is required to create the isolated branch.")

        current_source_sha = await self.get_ref_sha(owner, repo, actual_default)
        if current_source_sha != source_sha:
            raise GitHubValidationError("Repository source revision changed; restart the workflow before coding.")

        target = self.build_isolated_branch_name(issue_number, task_id)
        self.validate_target_branch(target, actual_default)
        existing = await self.get_branch(owner, repo, target)
        if existing is not None:
            if existing.get("protected") is True:
                raise GitHubBranchProtectionError("The existing isolated branch is protected.")
            head = existing.get("commit", {}).get("sha")
            if not isinstance(head, str) or not head:
                raise GitHubValidationError("Existing isolated branch has no verifiable head SHA.")
            return {
                "name": target, "status": "existing_remote", "created": False,
                "base_branch": actual_default, "base_sha": source_sha, "head_sha": head,
            }

        created = await self._client.post(
            f"{repo_path}/git/refs", json={"ref": f"refs/heads/{target}", "sha": source_sha}
        )
        created_sha = created.get("object", {}).get("sha") if isinstance(created, dict) else None
        verified = await self.get_branch(owner, repo, target)
        verified_sha = verified.get("commit", {}).get("sha") if verified else None
        if created_sha != source_sha or verified_sha != source_sha:
            raise GitHubValidationError("GitHub did not confirm the isolated branch at the pinned source SHA.")
        if verified.get("protected") is True:
            raise GitHubBranchProtectionError("The created isolated branch is unexpectedly protected.")
        return {
            "name": target, "status": "created_remote", "created": True,
            "base_branch": actual_default, "base_sha": source_sha, "head_sha": verified_sha,
        }

    async def prepare_isolated_branch(
        self, owner: str, repo: str, issue_number: int, task_id: str, *,
        expected_default_branch: str, source_sha: str, source_branch: str | None = None,
    ) -> dict[str, Any]:
        """Verify a future isolated branch without creating remote Git state."""

        repo_path = f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}"
        metadata = await self._client.get(repo_path)
        actual_default = metadata.get("default_branch") if isinstance(metadata, dict) else None
        permissions = metadata.get("permissions", {}) if isinstance(metadata, dict) else {}
        if source_branch is None and actual_default != expected_default_branch:
            raise GitHubValidationError("Repository default branch changed; restart repository analysis.")
        if not any(permissions.get(name) is True for name in ("push", "maintain", "admin")):
            raise GitHubPermissionError("GitHub contents write permission is required for publication.")
        approved_base = source_branch or expected_default_branch
        current_source_sha = await self.get_ref_sha(owner, repo, approved_base)
        if current_source_sha != source_sha:
            raise GitHubValidationError("Repository source revision changed; restart the workflow before coding.")
        target = self.build_isolated_branch_name(issue_number, task_id)
        self.validate_target_branch(target, actual_default)
        if await self.get_branch(owner, repo, target) is not None:
            raise GitHubValidationError(
                "The proposed publication branch already exists; choose a clean isolated branch."
            )
        return {
            "name": target, "status": "proposed", "created": False,
            "base_branch": approved_base, "base_sha": source_sha, "head_sha": None,
        }
