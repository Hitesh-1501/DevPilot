"""Testing Agent planning contract with a fail-closed execution boundary."""

from pathlib import PurePosixPath
from typing import Any

from ai.agents.post_change_schemas import TestingResult
from ai.execution import DockerExecutionError, DockerTestRunner


class TestingAgent:
    """Describe relevant tests without executing untrusted repository code.

    A future isolated runner may supply measured command results. Until then the
    product records `not_run`, never a fabricated pass or coverage value.
    """

    def analyze(self, changes: list[dict[str, Any]]) -> TestingResult:
        paths = sorted({
            str(file["path"])
            for change in changes
            for file in (change.get("files") or [])
            if file.get("path")
        })
        recommendations: list[str] = []
        if any(path.endswith(".py") for path in paths):
            recommendations.append("Run the repository's approved Python tests that cover the changed modules.")
        if any(path.endswith((".ts", ".tsx", ".js", ".jsx")) for path in paths):
            recommendations.append("Run the repository's approved TypeScript checks and affected frontend tests.")
        if any(PurePosixPath(path).name.lower() in {"package.json", "requirements.txt"} for path in paths):
            recommendations.append("Reinstall dependencies in a disposable environment and run the complete regression suite.")
        if not recommendations:
            recommendations.append("Run the repository's approved regression suite in an isolated environment.")

        return TestingResult(
            status="not_run",
            summary="Test execution was not run because this DevPilot deployment has no configured disposable execution environment.",
            recommended_tests=recommendations,
            commands=[],
            coverage_percent=None,
            coverage_tool=None,
            regression_status="not_run",
            execution_environment="Unavailable; no repository code or generated patch was executed by the API process.",
        )

    def execute(self, changes: list[dict[str, Any]], runner: DockerTestRunner) -> TestingResult:
        baseline = self.analyze(changes)
        artifacts: dict[str, str] = {}
        for change in changes:
            for item in change.get("files") or []:
                if item.get("action") == "delete":
                    continue
                path, content = item.get("path"), item.get("new_content")
                if isinstance(path, str) and isinstance(content, str):
                    artifacts[path] = content
        python_paths = sorted(path for path in artifacts if path.endswith(".py"))
        if not python_paths:
            return baseline.model_copy(update={
                "summary": "No allowlisted test command supports the validated file types; nothing was executed.",
                "execution_environment": "Docker runner available, but this proposal has no supported Python artifacts.",
            })
        commands = [["python", "-m", "compileall", "-q", "."]]
        test_paths = [path for path in python_paths if PurePosixPath(path).name.startswith("test_")]
        if test_paths:
            commands.append(["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", *test_paths])
        try:
            results = runner.run(artifacts, commands)
        except DockerExecutionError as error:
            return baseline.model_copy(update={
                "summary": f"Isolated execution was rejected: {error}",
                "execution_environment": "Docker isolation failed closed; no unrestricted host execution occurred.",
            })
        failed = next((item for item in results if item.status != "passed"), None)
        regression_ran = bool(test_paths) and len(results) == 2
        if failed:
            return TestingResult(
                status="failed", summary=f"Isolated validation failed during: {failed.command}",
                recommended_tests=baseline.recommended_tests, commands=results,
                coverage_percent=None, coverage_tool=None,
                regression_status="failed" if regression_ran else "not_run",
                execution_environment="Disposable Docker container; non-root, network disabled, read-only root, bounded CPU/memory/PIDs/disk/time/output.",
            )
        return TestingResult(
            status="passed" if regression_ran else "not_run",
            summary=("All staged Python tests passed in the isolated runner." if regression_ran
                     else "Python syntax validation passed; no staged regression test file was available."),
            recommended_tests=baseline.recommended_tests, commands=results,
            coverage_percent=None, coverage_tool=None,
            regression_status="passed" if regression_ran else "not_run",
            execution_environment="Disposable Docker container; non-root, network disabled, read-only root, bounded CPU/memory/PIDs/disk/time/output.",
        )
