from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass
from typing import Mapping, Sequence

from ai.agents.coding_agent import CodeChangeResult, FileAction, PatchValidator


class TestingWorkspaceError(ValueError):
    """Raised when saved proposals cannot form a trusted test workspace."""
    __test__ = False


@dataclass(frozen=True)
class TestingWorkspace:
    __test__ = False
    files: dict[str, str]
    changed_files: list[str]
    source_revision: str
    digest: str


def proposal_digest(change: CodeChangeResult | Mapping[str, object]) -> str:
    validated = change if isinstance(change, CodeChangeResult) else CodeChangeResult.model_validate(change)
    payload = json.dumps(
        validated.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def materialize_testing_workspace(
    changes: Sequence[Mapping[str, object]],
    *,
    pinned_files: Mapping[str, str],
    authorized_paths: set[str],
    expected_digests: Mapping[str, str],
    dependencies_by_task: Mapping[str, set[str]],
    source_revision: str,
) -> TestingWorkspace:
    """Apply ordered proposals to a bounded pinned-revision file snapshot."""

    if len(source_revision) != 40 or any(char not in "0123456789abcdefABCDEF" for char in source_revision):
        raise TestingWorkspaceError("The workflow has no valid pinned source revision.")

    validator = PatchValidator()
    try:
        allowed = {validator.sanitize_path(path) for path in authorized_paths}
        files = {validator.sanitize_path(path): content for path, content in pinned_files.items()}
    except ValueError as error:
        raise TestingWorkspaceError(f"The approved test scope is invalid: {error}") from error
    if len(files) != len(pinned_files):
        raise TestingWorkspaceError("The pinned workspace contains duplicate paths.")
    if any(not isinstance(content, str) for content in files.values()):
        raise TestingWorkspaceError("Pinned repository evidence must contain text files.")

    changed_files: list[str] = []
    last_task_by_path: dict[str, str] = {}
    for raw_change in changes:
        change = CodeChangeResult.model_validate(raw_change)
        expected = expected_digests.get(change.task_id)
        actual = proposal_digest(change)
        if not isinstance(expected, str) or not hmac.compare_digest(expected, actual):
            raise TestingWorkspaceError(
                f"Saved proposal digest mismatch for task {change.task_id}. Regenerate or review the proposal before testing."
            )

        change_paths = {validator.sanitize_path(item.path) for item in change.files}
        if not change_paths <= allowed:
            outside = sorted(change_paths - allowed)[0]
            raise TestingWorkspaceError(f"Proposal path '{outside}' is outside the approved test scope.")
        dependencies = dependencies_by_task.get(change.task_id)
        if dependencies is None:
            raise TestingWorkspaceError(f"Task {change.task_id} has no saved dependency binding.")
        for path in change_paths:
            prior_task = last_task_by_path.get(path)
            if prior_task is not None and prior_task not in dependencies:
                raise TestingWorkspaceError(
                    f"Tasks {prior_task} and {change.task_id} both change '{path}' without a saved dependency order."
                )
        trusted = {path: files[path] for path in change_paths if path in files}
        creates = {
            validator.sanitize_path(item.path)
            for item in change.files
            if item.action == FileAction.CREATE
        }
        validation = validator.validate_code_change(
            change,
            expected_task_id=change.task_id,
            allowed_files=change_paths,
            trusted_originals=trusted,
            authorized_create_files=creates,
            config_authorized_files=(),
        )
        if not validation.is_valid:
            raise TestingWorkspaceError(
                f"Proposal {change.task_id} no longer matches its trusted baseline: "
                + "; ".join(validation.errors)
            )

        for item in change.files:
            path = validator.sanitize_path(item.path)
            if item.action == FileAction.DELETE:
                files.pop(path, None)
            else:
                assert item.new_content is not None
                files[path] = item.new_content
            if path not in changed_files:
                changed_files.append(path)
            last_task_by_path[path] = change.task_id

    digest_payload = json.dumps(
        {"source_revision": source_revision.lower(), "files": files},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return TestingWorkspace(
        files=files,
        changed_files=changed_files,
        source_revision=source_revision.lower(),
        digest=hashlib.sha256(digest_payload.encode("utf-8")).hexdigest(),
    )
