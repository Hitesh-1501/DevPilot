"""Testing Agent planning and bounded isolated execution."""

from pathlib import PurePosixPath
from typing import Any

from ai.agents.post_change_schemas import TestingResult
from ai.agents.testing_agent.workspace import TestingWorkspace
from ai.execution import DockerExecutionError, DockerTestRunner, build_python_execution_plan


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
            limitations.append("JavaScript and TypeScript runtime profiles are not enabled in Batch B.")
            recommendations.append("Run the approved JavaScript or TypeScript checks in a separately configured disposable environment.")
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
        runner: DockerTestRunner,
        workspace: TestingWorkspace,
    ) -> TestingResult:
        baseline = self.analyze(changes)
        artifacts = workspace.files
        plan = build_python_execution_plan(runner.profile, artifacts)
        if not plan.steps:
            limitations = list(baseline.limitations)
            limitations.append("Batch B executes only the approved Python profile; other language profiles remain unavailable.")
            return baseline.model_copy(update={
                "summary": "The proposal workspace was verified, but it contains no Python files supported by the approved profile.",
                "execution_environment": "Approved Python profile available; no supported phase was selected.",
                "execution_availability": "available",
                "proposal_verification": "verified",
                "source_revision": workspace.source_revision,
                "workspace_digest": workspace.digest,
                "verified_files": workspace.changed_files,
                "limitations": limitations,
                "evidence_schema_version": 2,
                "runtime_profile_id": runner.profile.profile_id,
                "runtime_profile_version": runner.profile.version,
                "verified_image_digest": runner.profile.image_digest,
            })

        try:
            results = runner.run(artifacts, plan)
        except DockerExecutionError as error:
            return baseline.model_copy(update={
                "summary": f"The proposed-code workspace was verified, but isolated execution was unavailable: {error}",
                "execution_environment": "Docker isolation failed closed; no unrestricted host execution occurred.",
                "proposal_verification": "verified",
                "source_revision": workspace.source_revision,
                "workspace_digest": workspace.digest,
                "verified_files": workspace.changed_files,
                "evidence_schema_version": 2,
                "runtime_profile_id": runner.profile.profile_id,
                "runtime_profile_version": runner.profile.version,
                "verified_image_digest": runner.profile.image_digest,
                "runner_unavailable_reason": str(error),
            })

        compile_phase = next((item for item in results if item.phase == "compilation"), None)
        test_phase = next((item for item in results if item.phase == "pytest"), None)
        failed = next((item for item in results if item.status != "passed"), None)
        pytest_ran = test_phase is not None and test_phase.status in {"passed", "failed", "timed_out"}
        if failed:
            cancelled = failed.status == "cancelled"
            return TestingResult(
                status="failed",
                summary=(
                    f"Isolated proposed-code validation was cancelled during: {failed.command}"
                    if cancelled else f"Isolated proposed-code validation failed during: {failed.command}"
                ),
                recommended_tests=baseline.recommended_tests,
                commands=results,
                coverage_percent=None,
                coverage_tool=None,
                regression_status="failed" if pytest_ran else "not_run",
                execution_environment=ISOLATION_DESCRIPTION,
                execution_availability="available",
                proposal_verification="verified",
                source_revision=workspace.source_revision,
                workspace_digest=workspace.digest,
                verified_files=workspace.changed_files,
                limitations=baseline.limitations,
                evidence_schema_version=2,
                runtime_profile_id=runner.profile.profile_id,
                runtime_profile_version=runner.profile.version,
                verified_image_digest=runner.profile.image_digest,
                compile_phase=compile_phase,
                test_phase=test_phase,
                cancellation_reason="The exact in-process runner attempt was cancelled." if cancelled else None,
            )
        return TestingResult(
            status="passed" if pytest_ran else "not_run",
            summary=(
                "All staged pytest tests passed against the verified proposed-code workspace."
                if pytest_ran
                else "Allowlisted syntax and type checks passed against the verified proposed-code workspace; no regression test command ran."
            ),
            recommended_tests=baseline.recommended_tests,
            commands=results,
            coverage_percent=None,
            coverage_tool=None,
            regression_status="passed" if pytest_ran else "not_run",
            execution_environment=ISOLATION_DESCRIPTION,
            execution_availability="available",
            proposal_verification="verified",
            source_revision=workspace.source_revision,
            workspace_digest=workspace.digest,
            verified_files=workspace.changed_files,
            limitations=baseline.limitations,
            evidence_schema_version=2,
            runtime_profile_id=runner.profile.profile_id,
            runtime_profile_version=runner.profile.version,
            verified_image_digest=runner.profile.image_digest,
            compile_phase=compile_phase,
            test_phase=test_phase,
        )
