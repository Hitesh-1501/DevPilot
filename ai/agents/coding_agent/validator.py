from __future__ import annotations

import ast
import json
import posixpath
import re
from typing import Collection

from ai.agents.coding_agent.schemas import CodeChangeResult, FileAction, PatchValidationResult

DEFAULT_PROTECTED_PATTERNS = [
    r"^\.git(/|$)",
    r"^\.env(\..+)?$",
    r"^\.github(/|$)",
    r"^\.ssh(/|$)",
    r"^\.aws(/|$)",
]

DEFAULT_CONFIG_FILES = {
    "dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "package.json",
    "package-lock.json",
    "requirements.txt",
    "pyproject.toml",
    "alembic.ini",
}


class PatchValidator:
    """Deterministic validation guardrails for AI-generated code changes."""

    def __init__(
        self,
        protected_patterns: list[str] | None = None,
        config_files: set[str] | None = None,
    ) -> None:
        self._protected_patterns = [
            re.compile(p, re.IGNORECASE) for p in (protected_patterns or DEFAULT_PROTECTED_PATTERNS)
        ]
        self._config_files = {f.lower() for f in (config_files or DEFAULT_CONFIG_FILES)}

    def sanitize_path(self, raw_path: str) -> str:
        """Normalize a path and reject traversal attacks."""
        if not raw_path or not raw_path.strip():
            raise ValueError("File path cannot be empty.")

        p = raw_path.strip().replace("\\", "/")

        if "\x00" in p:
            raise ValueError(f"Null byte detected in path '{raw_path}'.")

        # Reject Windows drive letters
        if len(p) >= 2 and p[1] == ":" and p[0].isalpha():
            raise ValueError(f"Absolute Windows path not allowed: '{raw_path}'.")

        # Reject absolute paths
        if p.startswith("/"):
            raise ValueError(f"Absolute path not allowed: '{raw_path}'.")

        # Normalize path
        normalized = posixpath.normpath(p)

        # Reject escaping root
        if normalized == ".." or normalized.startswith("../"):
            raise ValueError(f"Path traversal detected: '{raw_path}' attempts to escape repository root.")

        return normalized

    def is_protected_file(
        self,
        normalized_path: str,
        task_authorized_files: Collection[str] = (),
    ) -> tuple[bool, str | None]:
        """Check if file is protected, allowing config files only when task-authorized."""
        # 1. Security-sensitive files (.git, .env, .ssh, .aws) are strictly forbidden under all circumstances
        for pattern in self._protected_patterns:
            if pattern.search(normalized_path):
                return True, f"Modifications to security-sensitive file or directory '{normalized_path}' are strictly forbidden."

        # 2. Configuration files (Dockerfile, package.json, requirements.txt)
        basename = posixpath.basename(normalized_path).lower()
        if basename in self._config_files:
            normalized_auth = {posixpath.normpath(f.replace("\\", "/")).lower() for f in (task_authorized_files or ())}
            if normalized_path.lower() in normalized_auth:
                return False, None
            return True, (
                f"Configuration file '{normalized_path}' is protected by default. "
                "It can only be modified when explicitly authorized in the task's related files."
            )

        return False, None

    def validate_syntax(self, path: str, content: str | None) -> list[str]:
        """Check syntax of code modifications (Python AST, JSON)."""
        errors: list[str] = []
        if not content:
            return errors

        ext = posixpath.splitext(path)[1].lower()

        if ext == ".py":
            try:
                ast.parse(content, filename=path)
            except SyntaxError as exc:
                errors.append(f"Python syntax error in '{path}' at line {exc.lineno}: {exc.msg}")

        elif ext in (".json", ".jsonc") and not ext.endswith("c"):
            try:
                json.loads(content)
            except Exception as exc:
                errors.append(f"JSON format error in '{path}': {exc}")

        return errors

    def validate_code_change(
        self,
        change: CodeChangeResult,
        allowed_files: Collection[str] | None = None,
        task_authorized_files: Collection[str] | None = None,
    ) -> PatchValidationResult:
        """Run all deterministic validation checks on a CodeChangeResult."""
        errors: list[str] = []
        warnings: list[str] = []
        validated_files: list[str] = []

        if not change.files:
            return PatchValidationResult(
                is_valid=False,
                errors=["CodeChangeResult contains no file modifications."],
            )

        # Normalize allowed files set
        normalized_allowed = (
            {posixpath.normpath(f.replace("\\", "/")) for f in allowed_files}
            if allowed_files is not None
            else None
        )

        auth_set = (
            {posixpath.normpath(f.replace("\\", "/")) for f in task_authorized_files}
            if task_authorized_files
            else set()
        )

        for mod in change.files:
            # 1. Path safety
            try:
                clean_path = self.sanitize_path(mod.path)
            except ValueError as exc:
                errors.append(str(exc))
                continue

            # 2. Scope check: file must be in allowed files if an allowed list was provided
            if normalized_allowed is not None and clean_path not in normalized_allowed:
                # If creating a new file, check if it's authorized or warn
                if mod.action == FileAction.CREATE:
                    warnings.append(f"Task created new file '{clean_path}' not previously declared in plan.")
                else:
                    errors.append(
                        f"Unrelated file modification rejected: '{clean_path}' is not in the assigned task's allowed files."
                    )
                    continue

            # 3. Protected file check (with task authorization bypass per Instruction 5)
            is_prot, reason = self.is_protected_file(clean_path, task_authorized_files=auth_set)
            if is_prot and reason:
                errors.append(reason)
                continue

            # 4. Action and content consistency
            if mod.action in (FileAction.MODIFY, FileAction.CREATE):
                if mod.new_content is None and not mod.patch:
                    errors.append(f"File '{clean_path}' marked for {mod.action.value} but provides neither new_content nor patch.")
                    continue

                # 5. Syntax validation on new content
                if mod.new_content is not None:
                    syntax_errors = self.validate_syntax(clean_path, mod.new_content)
                    errors.extend(syntax_errors)

            validated_files.append(clean_path)

        is_valid = len(errors) == 0 and len(validated_files) > 0
        return PatchValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            validated_files=validated_files,
        )
