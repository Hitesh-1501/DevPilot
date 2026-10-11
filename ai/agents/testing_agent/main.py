"""Testing Agent planning contract with a fail-closed execution boundary."""

from pathlib import PurePosixPath
from typing import Any

from ai.agents.post_change_schemas import TestingResult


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
