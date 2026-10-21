"""Testing Agent planning and bounded isolated execution."""

from pathlib import PurePosixPath
from typing import Any

from ai.agents.post_change_schemas import TestingResult
from ai.agents.testing_agent.workspace import TestingWorkspace
from ai.execution import DockerExecutionError, DockerTestRunner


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
            recommendations.append("Run allowlisted JavaScript syntax or TypeScript project checks using existing staged configuration and dependencies.")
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
        commands: list[list[str]] = []

        python_paths = sorted(path for path in artifacts if path.endswith(".py"))
        if python_paths:
            commands.append(["python", "-m", "compileall", "-q", "."])
            test_paths = [
                path for path in python_paths
                if PurePosixPath(path).name.startswith("test_")
                or PurePosixPath(path).name.endswith("_test.py")
            ][:12]
            if test_paths:
                commands.append(["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", *test_paths])

        changed_javascript = sorted(
            path for path in workspace.changed_files
            if path in artifacts and path.endswith((".js", ".mjs", ".cjs"))
        )
        for path in changed_javascript[: max(0, 4 - len(commands))]:
            commands.append(["node", "--check", path])

        changed_typescript = any(path.endswith((".ts", ".tsx")) for path in workspace.changed_files)
        if changed_typescript and "tsconfig.json" in artifacts and len(commands) < 4:
            commands.append([
                "tsc", "--noEmit", "--pretty", "false", "--incremental", "false",
                "--project", "tsconfig.json",
            ])

        if not commands:
            limitations = list(baseline.limitations)
            if changed_typescript and "tsconfig.json" not in artifacts:
                limitations.append("TypeScript verification requires an approved tsconfig.json in the materialized scope.")
            return baseline.model_copy(update={
                "summary": "The proposal workspace was verified, but no allowlisted command supports its staged files.",
                "execution_environment": "Approved runner available; no supported command was selected.",
                "execution_availability": "available",
                "proposal_verification": "verified",
                "source_revision": workspace.source_revision,
                "workspace_digest": workspace.digest,
                "verified_files": workspace.changed_files,
                "limitations": limitations,
            })

        try:
            results = runner.run(artifacts, commands)
        except DockerExecutionError as error:
            return baseline.model_copy(update={
                "summary": f"The proposed-code workspace was verified, but isolated execution was unavailable: {error}",
                "execution_environment": "Docker isolation failed closed; no unrestricted host execution occurred.",
                "proposal_verification": "verified",
                "source_revision": workspace.source_revision,
                "workspace_digest": workspace.digest,
                "verified_files": workspace.changed_files,
            })

        failed = next((item for item in results if item.status != "passed"), None)
        pytest_ran = any(result.command.startswith("python -m pytest ") for result in results)
        if failed:
            return TestingResult(
                status="failed",
                summary=f"Isolated proposed-code validation failed during: {failed.command}",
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
        )
