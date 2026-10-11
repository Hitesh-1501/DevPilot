"""Evidence-derived impact analysis for validated code proposals."""

import json
from pathlib import PurePosixPath
from typing import Any

from ai.agents.post_change_schemas import (
    AffectedComponent,
    DependencyChange,
    ImpactAnalysisResult,
)


def _module(path: str) -> str:
    parts = PurePosixPath(path).parts
    return "/".join(parts[:2]) if len(parts) > 1 else path


def _json_dependencies(content: str | None) -> dict[str, str] | None:
    if content is None:
        return {}
    try:
        payload = json.loads(content)
    except (TypeError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    result: dict[str, str] = {}
    for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
        values = payload.get(section, {})
        if isinstance(values, dict):
            result.update({str(key): str(value) for key, value in values.items()})
    return result


def _requirements(content: str | None) -> dict[str, str]:
    result: dict[str, str] = {}
    for raw in (content or "").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(("-r", "--")):
            continue
        for marker in ("==", ">=", "<=", "~=", "!=", ">", "<"):
            if marker in line:
                name, version = line.split(marker, 1)
                result[name.strip().lower()] = marker + version.strip()
                break
        else:
            result[line.lower()] = "unversioned"
    return result


def _dependency_map(path: str, content: str | None) -> dict[str, str] | None:
    name = PurePosixPath(path).name.lower()
    if name == "package.json":
        return _json_dependencies(content)
    if name.startswith("requirements") and name.endswith(".txt"):
        return _requirements(content)
    return None


class ImpactAnalyzerAgent:
    def analyze(
        self,
        changes: list[dict[str, Any]],
        repository_understanding: dict[str, Any] | None,
    ) -> ImpactAnalysisResult:
        changed_paths = {
            str(file["path"])
            for change in changes
            for file in (change.get("files") or [])
            if file.get("path")
        }
        modules = sorted({_module(path) for path in changed_paths})
        warnings: list[str] = []
        dependencies: list[DependencyChange] = []

        for change in changes:
            for file in change.get("files") or []:
                path = str(file.get("path") or "")
                before = _dependency_map(path, file.get("original_content"))
                after = _dependency_map(path, file.get("new_content"))
                if before is None and after is None:
                    continue
                if before is None or after is None:
                    warnings.append(f"Dependency changes in {path} could not be parsed safely.")
                    continue
                for name in sorted(set(before) | set(after)):
                    old, new = before.get(name), after.get(name)
                    if old == new:
                        continue
                    action = "added" if old is None else "removed" if new is None else "changed"
                    dependencies.append(
                        DependencyChange(
                            manifest=path,
                            dependency=name,
                            action=action,
                            before=old,
                            after=new,
                        )
                    )

        components: list[AffectedComponent] = []
        seen: set[tuple[str, str, str]] = set()
        for relation in (repository_understanding or {}).get("relationships", []):
            source, target = relation.get("source"), relation.get("target")
            if source in changed_paths:
                changed, evidence = source, target
            elif target in changed_paths:
                changed, evidence = target, source
            else:
                continue
            if not isinstance(evidence, str) or not evidence:
                continue
            key = (changed, evidence, str(relation.get("kind") or "related"))
            if key in seen:
                continue
            seen.add(key)
            components.append(
                AffectedComponent(
                    component=_module(evidence),
                    changed_path=changed,
                    evidence_path=evidence,
                    relationship=str(relation.get("description") or relation.get("kind") or "verified repository relationship"),
                )
            )

        if not components and changed_paths:
            warnings.append("No repository-verified cross-file relationships matched the changed paths.")

        return ImpactAnalysisResult(
            modified_modules=modules,
            affected_components=components,
            dependency_changes=dependencies,
            warnings=warnings,
        )
