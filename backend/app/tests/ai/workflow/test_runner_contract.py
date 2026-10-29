from dataclasses import replace

import pytest

from ai.agents.post_change_schemas import TestingResult as HistoricalTestingResult
from ai.execution import (
    DockerExecutionError,
    DockerTestRunner,
    ExecutionStep,
    RuntimeProfileConfigurationError,
    ExecutionPlanError,
    build_python_execution_plan,
    python_runtime_profile,
    workspace_digest,
)
from ai.execution.docker_runner import _summary_count


DIGEST = "sha256:" + "a" * 64


@pytest.mark.parametrize("value", [None, "", "runner:latest", "sha256:short", "sha256:" + "g" * 64])
def test_python_profile_rejects_missing_mutable_and_malformed_images(value):
    with pytest.raises(RuntimeProfileConfigurationError, match="sha256"):
        python_runtime_profile(value)


def test_python_plan_is_server_generated_and_bounds_eligible_tests():
    profile = python_runtime_profile(DIGEST)
    artifacts = {"src/app.py": "value = 1\n"}
    artifacts.update({f"tests/test_{index}.py": "def test_ok(): assert True\n" for index in range(15)})
    with pytest.raises(ExecutionPlanError, match="12-file bound"):
        build_python_execution_plan(profile, artifacts)

    artifacts = {"src/app.py": "value = 1\n"}
    artifacts.update({f"tests/test_{index}.py": "def test_ok(): assert True\n" for index in range(12)})
    plan = build_python_execution_plan(profile, artifacts)
    assert plan.profile_id == "python-pytest"
    assert [step.phase for step in plan.steps] == ["compilation", "pytest"]
    assert len(plan.steps[1].selected_files) == 12
    assert plan.steps[1].argv[:6] == ("python", "-m", "pytest", "-q", "-p", "no:cacheprovider")


def test_runner_rejects_commands_and_images_not_generated_by_profile():
    profile = python_runtime_profile(DIGEST)
    artifacts = {"test_app.py": "def test_ok(): assert True\n"}
    source_revision = "a" * 40
    digest = workspace_digest(source_revision, artifacts)
    plan = build_python_execution_plan(profile, artifacts, source_revision=source_revision, workspace=digest)
    runner = DockerTestRunner(profile)

    forged_command = replace(plan, steps=(ExecutionStep("pytest", ("pip", "install", "evil")),))
    with pytest.raises(DockerExecutionError, match="server-owned runtime profile"):
        runner._validate_plan(
            forged_command, artifacts, source_revision=source_revision,
            expected_workspace_digest=digest,
        )
    forged_image = replace(plan, image_digest="sha256:" + "b" * 64)
    with pytest.raises(DockerExecutionError, match="server-owned runtime profile"):
        runner._validate_plan(
            forged_image, artifacts, source_revision=source_revision,
            expected_workspace_digest=digest,
        )


def test_no_eligible_tests_generates_compilation_only_plan():
    profile = python_runtime_profile(DIGEST)
    plan = build_python_execution_plan(profile, {"src/app.py": "value = 1\n"})
    assert [step.phase for step in plan.steps] == ["compilation"]


def test_historical_testing_evidence_remains_readable():
    historical = HistoricalTestingResult.model_validate({
        "status": "not_run", "summary": "Historical result.", "recommended_tests": [],
        "commands": [], "coverage_percent": None, "coverage_tool": None,
        "regression_status": "not_run", "execution_environment": "Unavailable.",
    })
    assert historical.evidence_schema_version == 1
    assert historical.runtime_profile_id is None
    assert historical.compile_phase is None


def test_pytest_summary_counts_are_only_recorded_when_present():
    output = "2 failed, 7 passed, 1 skipped in 0.12s"
    assert _summary_count(output, "passed") == 7
    assert _summary_count(output, "failed") == 2
    assert _summary_count(output, "skipped") == 1
    assert _summary_count("syntax ok", "passed") is None
