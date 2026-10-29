"""Testing Agent planning and bounded isolated execution."""

from pathlib import PurePosixPath
import time
from typing import Any, Mapping

from ai.agents.post_change_schemas import LanguageTestingResult, TestCommandResult, TestingResult
from ai.agents.testing_agent.workspace import TestingWorkspace
from ai.execution import (
    DockerExecutionError,
    DockerTestRunner,
    ExecutionPlanError,
    build_execution_plan,
    detect_languages,
)


ISOLATION_DESCRIPTION = (
    "Disposable Docker container; non-root, network disabled, read-only root, "
    "bounded CPU/memory/PIDs/disk/time/output."
)
MAX_WORKFLOW_COMMANDS = 24
WORKFLOW_DEADLINE_SECONDS = 90


def _dependency_missing(language: str, output: str) -> bool:
    folded = output.casefold()
    if language == "java":
        return "package " in folded and " does not exist" in folded
    markers = {
        "python": ("No module named",),
        "javascript": ("MODULE_NOT_FOUND", "ERR_MODULE_NOT_FOUND"),
        "typescript": ("TS2307", "Cannot find module"),
        "go": ("cannot find module", "no required module provides package", "module lookup disabled"),
        "rust": ("can't find crate", "unresolved import"),
        "c": ("No such file or directory",),
        "cpp": ("No such file or directory",),
    }
    return any(marker.casefold() in folded for marker in markers.get(language, ()))


class TestingAgent:
    def analyze(self, changes: list[dict[str, Any]], *, reason: str | None = None) -> TestingResult:
        paths = sorted({
            str(file["path"])
            for change in changes
            for file in (change.get("files") or [])
            if file.get("path")
        })
        recommendations: list[str] = []
        limitations: list[str] = []
        if any(path.endswith(".py") for path in paths):
            recommendations.append("Run Python syntax validation and the approved staged pytest files in the isolated runner.")
        if any(path.endswith((".ts", ".tsx", ".js", ".mjs", ".cjs")) for path in paths):
            recommendations.append("Run approved JavaScript syntax/tests or TypeScript type checks using their configured isolated profiles.")
        if any(path.endswith((".java", ".kt", ".go", ".rs", ".c", ".cc", ".cpp", ".cxx")) for path in paths):
            recommendations.append("Run the applicable server-owned compiler profile in the isolated runner; compilation alone is not test execution.")
        if any(path.endswith((".kts", ".xml")) for path in paths):
            limitations.append("Android projects and Kotlin scripts require separately approved execution profiles.")
        if any(PurePosixPath(path).name.lower() in {"package.json", "requirements.txt"} for path in paths):
            limitations.append("Dependency installation is disabled during execution; only dependencies already present in the approved runner may be used.")
        if not recommendations:
            recommendations.append("Run the repository's approved regression suite in an isolated environment.")

        return TestingResult(
            status="not_run",
            summary=reason or "Test execution was not requested or no configured disposable execution environment is available.",
            recommended_tests=recommendations,
            commands=[],
            coverage_percent=None,
            coverage_tool=None,
            regression_status="not_run",
            execution_environment="Unavailable; no repository code or generated patch was executed by the API process.",
            execution_availability="unavailable",
            proposal_verification="not_run",
            limitations=limitations,
        )

    def execute(
        self,
        changes: list[dict[str, Any]],
        runners: DockerTestRunner | Mapping[str, DockerTestRunner],
        workspace: TestingWorkspace,
    ) -> TestingResult:
        baseline = self.analyze(changes)
        artifacts = workspace.files
        runner_map = dict(runners) if isinstance(runners, Mapping) else {runners.profile.language: runners}
        detections = detect_languages(artifacts, workspace.changed_files)
        slots: list[LanguageTestingResult | tuple[Any, Any, Any]] = []
        commands: list[TestCommandResult] = []
        unavailable_reasons: list[str] = []
        execution_deadline = time.monotonic() + WORKFLOW_DEADLINE_SECONDS

        for detection in detections:
            if not detection.supported:
                slots.append(LanguageTestingResult(
                    language=detection.language, status="not_run", reason_code="unsupported_language",
                    summary=detection.reason, detected_files=list(detection.files), limitations=[detection.reason],
                ))
                continue
            runner = runner_map.get(detection.language)
            if runner is None:
                reason = f"The {detection.language} runtime profile has no verified configured image."
                unavailable_reasons.append(reason)
                slots.append(LanguageTestingResult(
                    language=detection.language, status="not_run", reason_code="runner_unavailable",
                    summary=reason, detected_files=list(detection.files), config_files=list(detection.config_files),
                ))
                continue
            try:
                plan = build_execution_plan(
                    runner.profile, artifacts, source_revision=workspace.source_revision,
                    workspace=workspace.digest,
                )
            except ExecutionPlanError as error:
                slots.append(LanguageTestingResult(
                    language=detection.language, status="not_run", reason_code=error.reason_code,
                    summary=str(error), detected_files=list(detection.files), config_files=list(detection.config_files),
                    runtime_profile_id=runner.profile.profile_id, runtime_profile_version=runner.profile.version,
                    verified_image_digest=runner.profile.image_digest, toolchain=runner.profile.toolchain,
                    limitations=[str(error)],
                ))
                continue
            if not plan.steps:
                slots.append(LanguageTestingResult(
                    language=detection.language, status="not_run", reason_code="no_tests",
                    summary="No supported phase was selected from the verified staged files.",
                    detected_files=list(detection.files), config_files=list(detection.config_files),
                    runtime_profile_id=runner.profile.profile_id, runtime_profile_version=runner.profile.version,
                    verified_image_digest=runner.profile.image_digest, toolchain=runner.profile.toolchain,
                ))
                continue
            slots.append((detection, runner, plan))

        total_planned_commands = sum(len(plan.steps) for item in slots if isinstance(item, tuple)
                                     for plan in (item[2],))
        if total_planned_commands > MAX_WORKFLOW_COMMANDS:
            slots = [LanguageTestingResult(
                language=item[0].language, status="not_run", reason_code="budget_exceeded",
                summary=(f"The complete mixed-language plan requires {total_planned_commands} commands, "
                         f"exceeding the {MAX_WORKFLOW_COMMANDS}-command workflow budget; no profile was started."),
                detected_files=list(item[0].files), config_files=list(item[0].config_files),
                runtime_profile_id=item[1].profile.profile_id,
                runtime_profile_version=item[1].profile.version,
                verified_image_digest=item[1].profile.image_digest,
                toolchain=item[1].profile.toolchain,
            ) if isinstance(item, tuple) else item for item in slots]

        language_results: list[LanguageTestingResult] = []
        for item in slots:
            if isinstance(item, LanguageTestingResult):
                language_results.append(item)
                continue
            detection, runner, plan = item
            try:
                phase_results = runner.run(
                    artifacts, plan, source_revision=workspace.source_revision,
                    workspace_digest=workspace.digest, deadline=execution_deadline,
                )
            except DockerExecutionError as error:
                reason = str(error)
                unavailable_reasons.append(f"{detection.language}: {reason}")
                language_results.append(LanguageTestingResult(
                    language=detection.language, status="not_run", reason_code="runner_unavailable",
                    summary=reason, detected_files=list(detection.files), config_files=list(detection.config_files),
                    runtime_profile_id=runner.profile.profile_id, runtime_profile_version=runner.profile.version,
                    verified_image_digest=runner.profile.image_digest, toolchain=runner.profile.toolchain,
                ))
                continue
            commands.extend(phase_results)
            failure = next((item for item in phase_results if item.status != "passed"), None)
            cleanup_failure = next((item for item in phase_results
                                    if item.cleanup_attempted and item.cleanup_succeeded is False), None)
            compile_phases = [item for item in phase_results if item.phase in {"compilation", "syntax", "typecheck"}]
            test_phases = [item for item in phase_results if item.phase in {
                "pytest", "node_test", "typescript_test", "java_test", "kotlin_test",
                "go_test", "rust_test", "c_test", "cpp_test",
            }]
            compile_status = next((item.status for item in compile_phases if item.status != "passed"), "passed" if compile_phases else "not_run")
            test_status = next((item.status for item in test_phases if item.status != "passed"), "passed" if test_phases else "not_run")
            if failure or cleanup_failure:
                failed_phase = failure or cleanup_failure
                assert failed_phase is not None
                dependency_missing = _dependency_missing(detection.language, failed_phase.output)
                reason_code = "dependency_unavailable" if dependency_missing else (
                    "runtime_error" if cleanup_failure else
                    "timed_out" if failed_phase.status == "timed_out" else "cancelled" if failed_phase.status == "cancelled"
                    else "test_failure" if failed_phase.phase in {
                        "pytest", "node_test", "typescript_test", "java_test", "kotlin_test",
                        "go_test", "rust_test", "c_test", "cpp_test",
                    } else "compile_error"
                )
                status = "failed"
                summary = (f"{detection.language} validation completed but isolated cleanup was not confirmed."
                           if cleanup_failure else f"{detection.language} validation failed during {failed_phase.phase}.")
            elif test_phases:
                reason_code, status = "completed", "passed"
                summary = f"All selected {detection.language} tests and prerequisite checks passed."
            else:
                reason_code, status = "no_tests", "not_run"
                summary = f"{detection.language} validation passed, but no automated test phase ran."
            language_results.append(LanguageTestingResult(
                language=detection.language, status=status, reason_code=reason_code, summary=summary,
                detected_files=list(detection.files), config_files=list(detection.config_files),
                runtime_profile_id=runner.profile.profile_id, runtime_profile_version=runner.profile.version,
                verified_image_digest=runner.profile.image_digest, toolchain=runner.profile.toolchain,
                runner_available=True,
                compile_status=compile_status, test_status=test_status, phases=phase_results,
                limitations=[] if test_phases else ["Compilation, syntax, or type checking is not automated test execution."],
            ))

        any_failed = any(item.status == "failed" for item in language_results)
        all_tested = bool(language_results) and all(item.status == "passed" for item in language_results)
        any_test_failed = any(item.test_status in {"failed", "timed_out", "cancelled"} for item in language_results)
        aggregate_status = "failed" if any_failed else "passed" if all_tested else "not_run"
        regression_status = "failed" if any_test_failed else "passed" if all_tested else "not_run"
        profiles = [item for item in language_results if item.runtime_profile_id]
        compile_phase = next((item for item in commands if item.phase in {"compilation", "syntax", "typecheck"}), None)
        test_phase = next((item for item in commands if item.phase in {
            "pytest", "node_test", "typescript_test", "java_test", "kotlin_test",
            "go_test", "rust_test", "c_test", "cpp_test",
        }), None)
        limitations = list(baseline.limitations)
        limitations.extend(item.summary for item in language_results if item.status == "not_run")
        return TestingResult(
            status=aggregate_status,
            summary=("At least one language profile failed; passing profiles do not hide that failure." if any_failed
                     else "Every detected language profile completed its automated test phase." if all_tested
                     else "Validation completed partially; at least one detected language was untested, unsupported, or unavailable."),
            recommended_tests=baseline.recommended_tests, commands=commands,
            coverage_percent=None, coverage_tool=None, regression_status=regression_status,
            execution_environment=ISOLATION_DESCRIPTION if commands else "No configured profile executed; no host fallback occurred.",
            execution_availability="available" if commands else "unavailable",
            proposal_verification="verified", source_revision=workspace.source_revision,
            workspace_digest=workspace.digest, verified_files=workspace.changed_files,
            limitations=limitations[:20], evidence_schema_version=4,
            runtime_profile_id=profiles[0].runtime_profile_id if len(profiles) == 1 else None,
            runtime_profile_version=profiles[0].runtime_profile_version if len(profiles) == 1 else None,
            verified_image_digest=profiles[0].verified_image_digest if len(profiles) == 1 else None,
            compile_phase=compile_phase, test_phase=test_phase,
            runner_unavailable_reason=(unavailable_reasons[0].removeprefix("python: ") if len(unavailable_reasons) == 1 else "; ".join(unavailable_reasons)) or None,
            cancellation_reason="An exact in-process runner attempt was cancelled." if any(
                phase.status == "cancelled" for phase in commands) else None,
            language_results=language_results,
        )
