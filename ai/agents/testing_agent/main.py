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
        if any(path.endswith((".kt", ".kts", ".xml")) for path in paths):
            limitations.append("Android/Kotlin compilation and instrumented tests require a separately approved Android runner.")
            recommendations.append("Run the approved Android unit and instrumented suites in a disposable Android build environment.")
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
        language_results: list[LanguageTestingResult] = []
        commands: list[TestCommandResult] = []
        unavailable_reasons: list[str] = []
        total_planned_commands = 0
        execution_deadline = time.monotonic() + 90

        for detection in detections:
            if not detection.supported:
                language_results.append(LanguageTestingResult(
                    language=detection.language, status="not_run", reason_code="unsupported_language",
                    summary=detection.reason, detected_files=list(detection.files), limitations=[detection.reason],
                ))
                continue
            runner = runner_map.get(detection.language)
            if runner is None:
                reason = f"The {detection.language} runtime profile has no verified configured image."
                unavailable_reasons.append(reason)
                language_results.append(LanguageTestingResult(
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
                language_results.append(LanguageTestingResult(
                    language=detection.language, status="not_run", reason_code="invalid_configuration",
                    summary=str(error), detected_files=list(detection.files), config_files=list(detection.config_files),
                    runtime_profile_id=runner.profile.profile_id, runtime_profile_version=runner.profile.version,
                    verified_image_digest=runner.profile.image_digest, limitations=[str(error)],
                ))
                continue
            if not plan.steps:
                language_results.append(LanguageTestingResult(
                    language=detection.language, status="not_run", reason_code="no_tests",
                    summary="No supported phase was selected from the verified staged files.",
                    detected_files=list(detection.files), config_files=list(detection.config_files),
                    runtime_profile_id=runner.profile.profile_id, runtime_profile_version=runner.profile.version,
                    verified_image_digest=runner.profile.image_digest,
                ))
                continue
            total_planned_commands += len(plan.steps)
            if total_planned_commands > 16:
                language_results.append(LanguageTestingResult(
                    language=detection.language, status="not_run", reason_code="invalid_configuration",
                    summary="The mixed-language execution plan exceeds the 16-command workflow budget.",
                    detected_files=list(detection.files), config_files=list(detection.config_files),
                    runtime_profile_id=runner.profile.profile_id, runtime_profile_version=runner.profile.version,
                    verified_image_digest=runner.profile.image_digest,
                ))
                continue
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
                    verified_image_digest=runner.profile.image_digest,
                ))
                continue
            commands.extend(phase_results)
            failure = next((item for item in phase_results if item.status != "passed"), None)
            compile_phases = [item for item in phase_results if item.phase in {"compilation", "syntax", "typecheck"}]
            test_phases = [item for item in phase_results if item.phase in {"pytest", "node_test"}]
            compile_status = next((item.status for item in compile_phases if item.status != "passed"), "passed" if compile_phases else "not_run")
            test_status = next((item.status for item in test_phases if item.status != "passed"), "passed" if test_phases else "not_run")
            if failure:
                dependency_missing = any(marker in failure.output for marker in ("MODULE_NOT_FOUND", "ERR_MODULE_NOT_FOUND", "TS2307", "No module named"))
                reason_code = "dependency_unavailable" if dependency_missing else (
                    "timed_out" if failure.status == "timed_out" else "cancelled" if failure.status == "cancelled"
                    else "test_failure" if failure.phase in {"pytest", "node_test"} else "compile_error"
                )
                status = "failed"
                summary = f"{detection.language} validation failed during {failure.phase}."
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
                verified_image_digest=runner.profile.image_digest, runner_available=True,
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
        test_phase = next((item for item in commands if item.phase in {"pytest", "node_test"}), None)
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
            limitations=limitations[:20], evidence_schema_version=3,
            runtime_profile_id=profiles[0].runtime_profile_id if len(profiles) == 1 else None,
            runtime_profile_version=profiles[0].runtime_profile_version if len(profiles) == 1 else None,
            verified_image_digest=profiles[0].verified_image_digest if len(profiles) == 1 else None,
            compile_phase=compile_phase, test_phase=test_phase,
            runner_unavailable_reason=(unavailable_reasons[0].removeprefix("python: ") if len(unavailable_reasons) == 1 else "; ".join(unavailable_reasons)) or None,
            cancellation_reason="An exact in-process runner attempt was cancelled." if any(
                phase.status == "cancelled" for phase in commands) else None,
            language_results=language_results,
        )
