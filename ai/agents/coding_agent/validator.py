from __future__ import annotations

import ast
import json
import posixpath
import xml.etree.ElementTree as ElementTree
from collections.abc import Collection, Mapping

from ai.agents.coding_agent.main import generate_unified_diff
from ai.agents.coding_agent.schemas import CodeChangeResult, FileAction, PatchValidationResult

PROTECTED_PARTS = {".git", ".ssh", ".aws", ".github"}
CONFIG_NAMES = {
    "dockerfile", "docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml",
    "package.json", "package-lock.json", "requirements.txt", "pyproject.toml", "alembic.ini",
    "cargo.toml", "go.mod", "go.sum", "gemfile", "makefile", ".gitmodules", ".npmrc",
}
CONFIG_SUFFIXES = (".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".config")
WINDOWS_DEVICES = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
MAX_TOTAL_PROPOSED_CHARS = 40_000


class PatchValidator:
    """Validates proposed content against a trusted, pinned repository baseline."""

    @staticmethod
    def sanitize_path(raw_path: str) -> str:
        if not raw_path or raw_path != raw_path.strip():
            raise ValueError("File path must be a non-empty repository-relative path.")
        if "\\" in raw_path or ":" in raw_path or raw_path.startswith("/"):
            raise ValueError("Absolute or backslash file paths are not allowed.")
        if any(ord(char) < 32 or char in "%*?<>|" for char in raw_path):
            raise ValueError("File path contains unsupported characters.")
        parts = raw_path.split("/")
        if any(part in {"", ".", ".."} or part.endswith((" ", ".")) for part in parts):
            raise ValueError("Path traversal or ambiguous path segments are not allowed.")
        if any(part.split(".")[0].upper() in WINDOWS_DEVICES for part in parts):
            raise ValueError("Windows device paths are not allowed.")
        return posixpath.normpath(raw_path)

    @staticmethod
    def protected_reason(path: str, config_authorized_files: Collection[str]) -> str | None:
        parts = path.lower().split("/")
        if any(part in PROTECTED_PARTS or part.startswith(".env") for part in parts):
            return f"Security-sensitive path '{path}' is protected."
        basename = parts[-1]
        if (basename in CONFIG_NAMES or basename.endswith(CONFIG_SUFFIXES)) and path not in config_authorized_files:
            return f"Configuration file '{path}' requires explicit human-authorized scope."
        return None

    @staticmethod
    def syntax_errors(path: str, content: str | None) -> list[str]:
        if content is None:
            return []
        try:
            if path.lower().endswith(".py"):
                ast.parse(content, filename=path)
            elif path.lower().endswith(".json"):
                json.loads(content)
            elif path.lower().endswith(".xml"):
                ElementTree.fromstring(content)
        except (SyntaxError, ValueError, ElementTree.ParseError) as error:
            return [f"Invalid supported syntax for '{path}': {error}"]
        return []

    def validate_code_change(
        self,
        change: CodeChangeResult,
        *,
        expected_task_id: str | None = None,
        allowed_files: Collection[str] = (),
        trusted_originals: Mapping[str, str] | None = None,
        authorized_create_files: Collection[str] = (),
        config_authorized_files: Collection[str] = (),
    ) -> PatchValidationResult:
        errors: list[str] = []
        validated: list[str] = []
        trusted = dict(trusted_originals or {})

        if expected_task_id is not None and change.task_id != expected_task_id:
            errors.append("Generated task ID does not match the requested workflow task.")
        if change.dependencies_added:
            errors.append("Dependency changes require separate explicit configuration-file authorization.")

        try:
            allowed = {self.sanitize_path(path) for path in allowed_files}
            creates = {self.sanitize_path(path) for path in authorized_create_files}
            config_scope = {self.sanitize_path(path) for path in config_authorized_files}
        except ValueError as error:
            return PatchValidationResult(is_valid=False, errors=[f"Invalid authorized scope: {error}"])

        seen: set[str] = set()
        total_chars = 0
        for item in change.files:
            try:
                path = self.sanitize_path(item.path)
            except ValueError as error:
                errors.append(str(error))
                continue

            folded = path.casefold()
            if folded in seen:
                errors.append(f"Duplicate file change rejected for '{path}'.")
                continue
            seen.add(folded)

            reason = self.protected_reason(path, config_scope)
            if reason:
                errors.append(reason)
                continue

            original = trusted.get(path)
            if item.action == FileAction.CREATE:
                if path not in creates or path not in allowed:
                    errors.append(f"Unauthorized file creation rejected for '{path}'.")
                    continue
                if original is not None:
                    errors.append(f"Cannot create existing file '{path}'.")
                    continue
                if item.new_content is None:
                    errors.append(f"Created file '{path}' must include full content.")
                    continue
            else:
                if path not in allowed:
                    errors.append(f"File '{path}' is outside the task-authorized scope.")
                    continue
                if original is None:
                    errors.append(f"Trusted original content is unavailable for '{path}'.")
                    continue
                if item.action == FileAction.MODIFY and item.new_content is None:
                    errors.append(f"Modified file '{path}' must include full content.")
                    continue
                if item.action == FileAction.DELETE and item.new_content is not None:
                    errors.append(f"Deleted file '{path}' must not include new content.")
                    continue

            proposed = None if item.action == FileAction.DELETE else item.new_content
            if item.original_content != original:
                errors.append(f"Original content mismatch for '{path}'.")
                continue
            expected_patch = generate_unified_diff(path, original, proposed)
            # Older saved delete proposals used a normal destination header.
            # Accept only that exact baseline-derived legacy representation;
            # new generation always emits /dev/null so Git removes the file.
            legacy_delete_patch = expected_patch.replace("+++ /dev/null\n", f"+++ b/{path}\n", 1)
            matching_patch = item.patch == expected_patch or (
                item.action == FileAction.DELETE and item.patch == legacy_delete_patch
            )
            if not matching_patch or not expected_patch:
                errors.append(f"Generated diff is missing or inconsistent for '{path}'.")
                continue
            if item.action == FileAction.MODIFY and proposed == original:
                errors.append(f"Modification for '{path}' does not change its content.")
                continue

            syntax = self.syntax_errors(path, proposed)
            if syntax:
                errors.extend(syntax)
                continue
            total_chars += len(proposed or "")
            validated.append(path)

        if total_chars > MAX_TOTAL_PROPOSED_CHARS:
            errors.append("Proposed code exceeds the bounded 40,000-character coding context limit.")
        return PatchValidationResult(
            is_valid=not errors and bool(validated), errors=errors, validated_files=validated
        )
