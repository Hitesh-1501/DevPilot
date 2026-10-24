"""Evidence-derived impact analysis for validated code proposals."""

import json
from pathlib import PurePosixPath
from typing import Any

from ai.agents.post_change_schemas import (
    AffectedComponent,
    DependencyChange,
    ImpactEvidence,
    ImpactAnalysisResult,
)


def _module(path: str) -> str:
    parts = PurePosixPath(path).parts
    return "/".join(parts[:2]) if len(parts) > 1 else path


def _canonical_path(path: object) -> str:
    if not isinstance(path, str):
        return ""
    normalized = path.strip().replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return PurePosixPath(normalized).as_posix() if normalized else ""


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
            _canonical_path(file["path"])
            for change in changes
            for file in (change.get("files") or [])
            if file.get("path")
        }
        modules = sorted({_module(path) for path in changed_paths})
        warnings: list[str] = []
        dependencies: list[DependencyChange] = []
        impact_evidence = [
            ImpactEvidence(fact="Validated proposal changes this file.", source="validated_change", paths=[path])
            for path in sorted(changed_paths)
        ]
        supported = {"package.json"}
        unsupported_names = {"pyproject.toml", "poetry.lock", "pdm.lock", "go.mod", "go.sum", "cargo.toml", "cargo.lock", "gemfile", "pom.xml", "build.gradle"}
        unsupported_manifests = sorted({
            path for path in changed_paths
            if PurePosixPath(path).name.lower() in unsupported_names
            and PurePosixPath(path).name.lower() not in supported
        })
        if unsupported_manifests:
            warnings.append("Dependency impact is incomplete for unsupported manifest formats: " + ", ".join(unsupported_manifests))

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
                    impact_evidence.append(ImpactEvidence(
                        fact=f"Dependency '{name}' was {action}.", source="manifest_diff", paths=[path]
                    ))

        components: list[AffectedComponent] = []
        seen: set[tuple[str, str, str]] = set()
        for relation in (repository_understanding or {}).get("relationships", []):
            source = _canonical_path(relation.get("source"))
            target = _canonical_path(relation.get("target"))
            if source in changed_paths:
                changed, evidence_path = source, target
            elif target in changed_paths:
                changed, evidence_path = target, source
            else:
                continue
            if not isinstance(evidence_path, str) or not evidence_path:
                continue
            key = (changed, evidence_path, str(relation.get("kind") or "related"))
            if key in seen:
                continue
            seen.add(key)
            components.append(
                AffectedComponent(
                    component=_module(evidence_path),
                    changed_path=changed,
                    evidence_path=evidence_path,
                    relationship=str(relation.get("description") or relation.get("kind") or "verified repository relationship"),
                )
            )
            impact_evidence.append(ImpactEvidence(
                fact=f"Repository analysis recorded a {key[2]} relationship.",
                source="repository_relationship", paths=[changed, evidence_path],
            ))

        if not components and changed_paths:
            warnings.append("No repository-verified cross-file relationships matched the changed paths.")

        risk_level = "high" if dependencies else "medium" if components or len(changed_paths) > 3 else "low"
        risk_rationale = (
            "Validated dependency manifest changes require compatibility and regression review."
            if dependencies else
            "Verified cross-file relationships or broad file scope may affect adjacent components."
            if risk_level == "medium" else
            "The validated proposal is narrowly scoped and no dependency changes were derived."
        )
        regression = [f"Exercise behavior that imports or calls {item.changed_path} from {item.evidence_path}." for item in components[:10]]
        if dependencies:
            regression.append("Install the changed dependency set in a disposable environment and run the approved regression suite.")
        if not regression:
            regression.append("Run focused tests for each changed module in a disposable environment.")

        return ImpactAnalysisResult(
            changed_files=sorted(changed_paths),
            modified_modules=modules,
            affected_components=components,
            dependency_changes=dependencies,
            risk_level=risk_level,
            risk_rationale=risk_rationale,
            compatibility_assessment="Derived from validated paths, supported manifest diffs, and repository relationships; runtime compatibility was not executed.",
            regression_recommendations=regression,
            evidence=impact_evidence,
            unsupported_manifests=unsupported_manifests,
            warnings=warnings,
        )
