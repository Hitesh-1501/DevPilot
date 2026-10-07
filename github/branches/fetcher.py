from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote

from github.utils.client import GitHubClient
from github.utils.exceptions import (
    GitHubError,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubValidationError,
)

FORBIDDEN_TARGET_BRANCHES = {"main", "master", "develop", "dev", "production", "prod"}


class GitHubBranchProtectionError(GitHubError):
    """Raised when an operation attempts to target or modify a protected or default branch."""


class BranchManager:
    """Manages branch operations and ensures isolated workspace branches for DevPilot."""

    def __init__(self, client: GitHubClient) -> None:
        self._client = client

    @staticmethod
    def sanitize_branch_component(value: str) -> str:
        """Sanitize a string for safe inclusion in a Git branch name."""
        cleaned = re.sub(r"[^a-zA-Z0-9_\-]", "-", value.strip())
        cleaned = re.sub(r"-+", "-", cleaned)
        return cleaned.strip("-_")

    @classmethod
    def build_isolated_branch_name(
        cls,
        issue_number: int,
        task_id: str | None = None,
    ) -> str:
        """Construct a standardized, safe isolated branch name."""
        clean_issue = str(issue_number)
        if task_id:
            clean_task = cls.sanitize_branch_component(task_id)
            return f"devpilot/issue-{clean_issue}-{clean_task}"
        return f"devpilot/issue-{clean_issue}"

    @classmethod
    def validate_target_branch(cls, branch_name: str, default_branch: str | None = None) -> None:
        """Ensure a branch name is never a protected, default, or main branch."""
        normalized = branch_name.strip().lower()
        if normalized in FORBIDDEN_TARGET_BRANCHES:
            raise GitHubBranchProtectionError(
                f"Target branch '{branch_name}' is a protected branch. "
                "AI-assisted code generation cannot target default/main branches directly."
            )
        if default_branch and normalized == default_branch.strip().lower():
            raise GitHubBranchProtectionError(
                f"Target branch '{branch_name}' matches the repository default branch ({default_branch}). "
                "Modifications must be isolated to a dedicated feature branch."
            )

    async def list_branches(
        self,
        owner: str,
        repo: str,
        *,
        per_page: int = 100,
    ) -> list[dict[str, Any]]:
        """List branches for the repository."""
        endpoint = f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}/branches"
        response = await self._client.get(endpoint, params={"per_page": per_page})
        return response if isinstance(response, list) else []

    async def get_branch(
        self,
        owner: str,
        repo: str,
        branch_name: str,
    ) -> dict[str, Any] | None:
        """Fetch details for a specific branch, returning None if not found."""
        endpoint = f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}/branches/{quote(branch_name, safe='')}"
        try:
            return await self._client.get(endpoint)
        except GitHubNotFoundError:
            return None

    async def get_ref_sha(
        self,
        owner: str,
        repo: str,
        ref_name: str,
    ) -> str:
        """Get the latest commit SHA for a ref or branch."""
        clean_ref = ref_name.removeprefix("refs/").removeprefix("heads/")
        endpoint = f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}/git/ref/heads/{quote(clean_ref, safe='')}"
        try:
            data = await self._client.get(endpoint)
            sha = data.get("object", {}).get("sha")
            if not sha:
                raise GitHubValidationError(f"Could not resolve commit SHA for branch '{ref_name}'.")
            return sha
        except GitHubNotFoundError:
            # Fallback to branches endpoint
            branch = await self.get_branch(owner, repo, clean_ref)
            if branch and branch.get("commit", {}).get("sha"):
                return branch["commit"]["sha"]
            raise GitHubNotFoundError(f"Branch ref '{ref_name}' was not found in repository {owner}/{repo}.")

    async def ensure_isolated_branch(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        task_id: str | None = None,
        *,
        base_branch: str = "main",
    ) -> dict[str, Any]:
        """Ensure an isolated branch exists for the task.

        If it already exists, returns its details.
        If not, creates it branching from the base branch latest commit SHA.
        """
        target_branch = self.build_isolated_branch_name(issue_number, task_id)
        self.validate_target_branch(target_branch, default_branch=base_branch)

        # Check if isolated branch already exists
        existing = await self.get_branch(owner, repo, target_branch)
        if existing is not None:
            return {
                "name": target_branch,
                "sha": existing.get("commit", {}).get("sha"),
                "created": False,
                "base_branch": base_branch,
            }

        # Resolve base branch SHA with auto-detection of default branch (master vs main)
        base_sha = None
        resolved_base = base_branch
        try:
            base_sha = await self.get_ref_sha(owner, repo, resolved_base)
        except GitHubNotFoundError:
            # Query repo metadata to detect the real default branch
            try:
                repo_meta = await self._client.get(f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}")
                repo_default = repo_meta.get("default_branch")
                if repo_default and repo_default != resolved_base:
                    resolved_base = repo_default
                    base_sha = await self.get_ref_sha(owner, repo, resolved_base)
            except Exception:
                pass

            # Fallback swap: main <-> master
            if not base_sha:
                alt = "master" if resolved_base == "main" else "main"
                try:
                    base_sha = await self.get_ref_sha(owner, repo, alt)
                    resolved_base = alt
                except Exception:
                    pass

        if not base_sha:
            raise GitHubNotFoundError(f"Branch ref '{base_branch}' was not found in repository {owner}/{repo}.")

        # Create new Git ref for the isolated branch
        endpoint = f"/repos/{quote(owner, safe='')}/{quote(repo, safe='')}/git/refs"
        try:
            created_ref = await self._client.post(
                endpoint,
                json={
                    "ref": f"refs/heads/{target_branch}",
                    "sha": base_sha,
                },
            )
            return {
                "name": target_branch,
                "sha": created_ref.get("object", {}).get("sha") or base_sha,
                "created": True,
                "base_branch": resolved_base,
            }
        except (GitHubPermissionError, GitHubNotFoundError, GitHubError) as exc:
            # If the user's token lacks write permissions on GitHub (e.g. fine-grained PAT without contents:write
            # or read-only OAuth scopes), gracefully track the isolated branch in the workspace state.
            return {
                "name": target_branch,
                "sha": base_sha,
                "created": False,
                "base_branch": resolved_base,
                "remote_warning": f"Remote branch creation skipped: {exc.message}",
            }
