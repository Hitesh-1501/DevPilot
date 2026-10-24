from __future__ import annotations

import os

import pytest

from ai.execution import DockerExecutionError, DockerTestRunner, RunnerLimits


pytestmark = [
    pytest.mark.docker_runner,
    pytest.mark.skipif(
        os.environ.get("RUN_DOCKER_RUNNER_TESTS") != "1",
        reason="Set RUN_DOCKER_RUNNER_TESTS=1 after building the approved runner image.",
    ),
]


def _runner(timeout: int = 30) -> DockerTestRunner:
    return DockerTestRunner("devpilot-test-runner:section7", RunnerLimits(timeout_seconds=timeout))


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
    results = _runner().run(
        {"test_isolation.py": source},
        [["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_isolation.py"]],
    )
    assert results[0].status == "passed"
    assert results[0].exit_code == 0
    assert results[0].passed_count == 1


def test_runner_persists_failed_exit_and_bounded_output():
    results = _runner().run(
        {"test_failure.py": "def test_failure():\n    assert False, 'bounded failure'\n"},
        [["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_failure.py"]],
    )
    assert results[0].status == "failed"
    assert results[0].exit_code == 1
    assert results[0].failed_count == 1
    assert "bounded failure" in results[0].output


def test_runner_kills_timed_out_container():
    results = _runner(timeout=1).run(
        {"test_timeout.py": "import time\ndef test_timeout():\n    time.sleep(30)\n"},
        [["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_timeout.py"]],
    )
    assert results[0].status == "timed_out"
    assert results[0].exit_code is None


def test_runner_rejects_protected_artifacts_before_docker_execution():
    with pytest.raises(DockerExecutionError, match="Protected files"):
        _runner().run(
            {".env": "SECRET=value"},
            [["python", "-m", "compileall", "-q", "."]],
        )


def test_runner_checks_javascript_syntax_without_executing_the_program():
    results = _runner().run(
        {"src/value.js": "export const value = 42;\n"},
        [["node", "--check", "src/value.js"]],
    )
    assert results[0].status == "passed"
    assert results[0].exit_code == 0


def test_runner_typechecks_typescript_with_the_staged_approved_config():
    results = _runner().run(
        {
            "tsconfig.json": '{"compilerOptions":{"strict":true},"include":["src/**/*.ts"]}\n',
            "src/value.ts": "export const value: number = 42;\n",
        },
        [[
            "tsc", "--noEmit", "--pretty", "false", "--incremental", "false",
            "--project", "tsconfig.json",
        ]],
    )
    assert results[0].status == "passed"
    assert results[0].exit_code == 0
