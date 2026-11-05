"""Evidence-derived impact analysis for validated code proposals."""

from pathlib import PurePosixPath
from typing import Any

from ai.agents.post_change_schemas import (
    AffectedComponent,
    DependencyChange,
    ImpactEvidence,
    ImpactAnalysisResult,
    ManifestAnalysis,
)
from ai.agents.impact_analyzer.manifests import (
    ManifestParseError, is_unsupported_manifest, parser_for,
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
        manifest_analyses: list[ManifestAnalysis] = []
        impact_evidence = [
            ImpactEvidence(fact="Validated proposal changes this file.", source="validated_change", paths=[path])
            for path in sorted(changed_paths)
        ]
        unsupported_manifests = sorted({
            path for path in changed_paths if is_unsupported_manifest(path)
        })
        if unsupported_manifests:
            warnings.append("Dependency impact is incomplete for unsupported manifest formats: " + ", ".join(unsupported_manifests))
            manifest_analyses.extend(ManifestAnalysis(
                path=path, format=PurePosixPath(path).name, status="unsupported",
                diagnostic="This manifest format is intentionally not parsed.",
            ) for path in unsupported_manifests)

        for change in changes:
            for file in change.get("files") or []:
                path = str(file.get("path") or "")
                parser_entry = parser_for(path)
                if parser_entry is None:
                    continue
                manifest_format, parser = parser_entry
                try:
                    before = parser(file.get("original_content"))
                    after = parser(file.get("new_content"))
                except ManifestParseError as error:
                    diagnostic = f"Dependency changes in {path} could not be parsed safely: {error}."
                    warnings.append(diagnostic)
                    manifest_analyses.append(ManifestAnalysis(
                        path=path, format=manifest_format, status="malformed", diagnostic=str(error),
                    ))
                    continue
                manifest_analyses.append(ManifestAnalysis(
                    path=path, format=manifest_format, status="parsed",
                    before_count=len(before), after_count=len(after),
                ))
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

        if len(dependencies) > 100:
            warnings.append("Dependency diff evidence was truncated to the first 100 deterministic entries.")
        if len(manifest_analyses) > 30:
            warnings.append("Manifest analysis evidence was truncated to the first 30 changed manifests.")

        return ImpactAnalysisResult(
            changed_files=sorted(changed_paths),
            modified_modules=modules,
            affected_components=components,
            dependency_changes=dependencies[:100],
            manifest_analyses=manifest_analyses[:30],
            risk_level=risk_level,
            risk_rationale=risk_rationale,
            compatibility_assessment="Derived from validated paths, supported manifest diffs, and repository relationships; runtime compatibility was not executed.",
            regression_recommendations=regression,
            evidence=impact_evidence[:100],
            unsupported_manifests=unsupported_manifests[:30],
            warnings=warnings[:20],
        )
