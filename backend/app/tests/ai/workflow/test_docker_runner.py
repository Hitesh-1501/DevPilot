from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

from ai.execution import (
    DockerExecutionError,
    DockerTestRunner,
    RunnerLimits,
    build_python_execution_plan,
    python_runtime_profile,
    workspace_digest,
    RunnerCancellation,
)
from ai.execution.runtime_profiles import ExecutionStep


pytestmark = [
    pytest.mark.docker_runner,
    pytest.mark.skipif(
        os.environ.get("RUN_DOCKER_RUNNER_TESTS") != "1",
        reason="Set RUN_DOCKER_RUNNER_TESTS=1 after building the approved runner image.",
    ),
]


def _runner(timeout: int = 30) -> DockerTestRunner:
    return DockerTestRunner(
        python_runtime_profile(os.environ.get("TEST_RUNNER_IMAGE_DIGEST")),
        RunnerLimits(timeout_seconds=timeout),
    )


def _run(runner: DockerTestRunner, artifacts: dict[str, str]):
    source_revision = "a" * 40
    digest = workspace_digest(source_revision, artifacts)
    plan = build_python_execution_plan(
        runner.profile, artifacts, source_revision=source_revision, workspace=digest,
    )
    return runner.run(
        artifacts, plan, source_revision=source_revision, workspace_digest=digest,
    )


def test_runner_passes_in_non_root_networkless_secret_free_read_only_container():
    source = """import os
import socket

def test_isolation():
    assert os.getuid() != 0
    assert 'GEMINI_API_KEY' not in os.environ
    assert 'GITHUB_TOKEN' not in os.environ
    with pytest.raises(OSError):
        socket.create_connection(('1.1.1.1', 53), timeout=0.2)
    with pytest.raises(OSError):
        open('/host-write-probe', 'w')
"""
    source = "import pytest\n" + source
    results = _run(_runner(), {"test_isolation.py": source})
    assert results[0].status == "passed"
    assert results[0].exit_code == 0
    assert results[-1].passed_count == 1


def test_runner_persists_failed_exit_and_bounded_output():
    results = _run(_runner(), {"test_failure.py": "def test_failure():\n    assert False, 'bounded failure'\n"})
    assert results[-1].status == "failed"
    assert results[-1].exit_code == 1
    assert results[-1].failed_count == 1
    assert "bounded failure" in results[-1].output


def test_runner_kills_timed_out_container():
    results = _run(_runner(timeout=1), {"test_timeout.py": "import time\ndef test_timeout():\n    time.sleep(30)\n"})
    assert results[-1].status == "timed_out"
    assert results[-1].exit_code is None


def test_runner_rejects_protected_artifacts_before_docker_execution():
    with pytest.raises(DockerExecutionError, match="Protected files"):
        runner = _runner()
        _run(runner, {".env": "SECRET=value", "app.py": "value = 1\n"})


def test_real_scratch_survives_sequential_phase_containers():
    """Probe mount lifetime with fixed fixture commands, never repository commands."""
    runner = _runner()
    token = RunnerCancellation.create()
    name = f"devpilot-testing-scratch-{token.attempt_id}"
    runner._create_scratch_volume(name, token.attempt_id)
    keeper = f"devpilot-scratch-keeper-{token.attempt_id}"
    try:
        runner._start_scratch_keeper(keeper, name, token.attempt_id)
        with tempfile.TemporaryDirectory(prefix="devpilot-scratch-probe-") as directory:
            root = Path(directory)
            for code in (
                "from pathlib import Path; Path('/scratch/probe').write_text('phase-one')",
                "from pathlib import Path; assert Path('/scratch/probe').read_text() == 'phase-one'",
            ):
                result = runner._run_one(root, name, ExecutionStep(
                    "compilation", ("python", "-c", code), (),
                ), token)
                assert result.status == "passed", result.output
                assert result.cleanup_succeeded is True
    finally:
        assert runner._remove_scratch_keeper(keeper) is None
        assert runner._remove_scratch_volume(name) is None
