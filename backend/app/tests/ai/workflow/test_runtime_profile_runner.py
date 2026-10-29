from __future__ import annotations

import io
import shutil
import subprocess
import uuid
from pathlib import Path

import pytest

from ai.execution import (
    DockerExecutionError,
    DockerTestRunner,
    RunnerCancellation,
    RunnerLimits,
    build_python_execution_plan,
    build_go_execution_plan,
    build_java_execution_plan,
    go_runtime_profile,
    java_runtime_profile,
    python_runtime_profile,
    workspace_digest,
)


DIGEST = "sha256:" + "a" * 64
SOURCE = "a" * 40


def _bound_plan(profile, artifacts):
    digest = workspace_digest(SOURCE, artifacts)
    return build_python_execution_plan(profile, artifacts, source_revision=SOURCE, workspace=digest), digest


def _run(runner, artifacts, plan, digest, **kwargs):
    return runner.run(artifacts, plan, source_revision=SOURCE, workspace_digest=digest, **kwargs)


class FakeProcess:
    def __init__(self, output: bytes = b"", *, exit_code: int | None = 0):
        self.stdout = io.BytesIO(output)
        self._exit_code = exit_code

    def poll(self):
        return self._exit_code

    def wait(self, timeout=None):
        if self._exit_code is None:
            raise subprocess.TimeoutExpired("docker", timeout)
        return self._exit_code


class CompletingProcess(FakeProcess):
    def __init__(self, cancellation):
        super().__init__(exit_code=0)
        self.cancellation = cancellation

    def poll(self):
        self.cancellation.cancel()
        return 0

def _docker_run_result(args, **kwargs):
    if args[:3] == ["docker", "run", "--detach"]:
        return subprocess.CompletedProcess(args, 0, stdout=b"keeper", stderr=b"")
    if args[:3] == ["docker", "image", "inspect"]:
        return subprocess.CompletedProcess(args, 0, stdout=(DIGEST + "\n").encode(), stderr=b"")
    if args[:2] == ["docker", "rm"]:
        return subprocess.CompletedProcess(args, 0, stdout=b"", stderr=b"")
    if args[:2] == ["docker", "kill"]:
        return subprocess.CompletedProcess(args, 0, stdout=b"", stderr=b"")
    if args[:3] == ["docker", "volume", "create"]:
        return subprocess.CompletedProcess(args, 0, stdout=b"", stderr=b"")
    if args[:3] == ["docker", "volume", "rm"]:
        return subprocess.CompletedProcess(args, 0, stdout=b"", stderr=b"")
    raise AssertionError(args)


class WorkspaceTemporaryDirectory:
    def __init__(self, **kwargs):
        self.path = Path.cwd() / f".runner-unit-{uuid.uuid4().hex}"

    def __enter__(self):
        self.path.mkdir()
        return str(self.path)

    def __exit__(self, *args):
        shutil.rmtree(self.path)


def _workspace_temp(monkeypatch):
    monkeypatch.setattr(
        "ai.execution.docker_runner.tempfile.TemporaryDirectory",
        WorkspaceTemporaryDirectory,
    )


def test_runner_uses_digest_no_pull_and_isolation_flags(monkeypatch):
    profile = python_runtime_profile(DIGEST)
    runner = DockerTestRunner(profile)
    artifacts = {"app.py": "value = 1\n"}
    plan, digest = _bound_plan(profile, artifacts)
    captured: list[str] = []
    calls: list[list[str]] = []

    monkeypatch.setattr("ai.execution.docker_runner.shutil.which", lambda _: "docker")
    def run(args, **kwargs):
        calls.append(args)
        return _docker_run_result(args, **kwargs)
    monkeypatch.setattr("ai.execution.docker_runner.subprocess.run", run)
    _workspace_temp(monkeypatch)

    def popen(args, **kwargs):
        captured.extend(args)
        return FakeProcess()

    monkeypatch.setattr("ai.execution.docker_runner.subprocess.Popen", popen)
    result = _run(runner, artifacts, plan, digest)[0]

    assert result.status == "passed"
    assert result.phase == "compilation"
    assert result.cleanup_succeeded is True
    assert captured[captured.index("--pull") + 1] == "never"
    assert "none" == captured[captured.index("--network") + 1]
    assert "ALL" == captured[captured.index("--cap-drop") + 1]
    assert DIGEST in captured
    assert not any("DOCKER_HOST=" in item for item in captured)
    scratch_mount = next(item for item in captured if item.startswith("type=volume,source=devpilot-testing-scratch-"))
    assert scratch_mount.endswith(",target=/scratch,volume-nocopy")
    create = next(args for args in calls if args[:3] == ["docker", "volume", "create"])
    assert "o=size=16m,noexec,nosuid,nodev,mode=1770,uid=65532,gid=65532" in create


def test_go_runner_uses_isolated_executable_scratch_and_offline_environment(monkeypatch):
    profile = go_runtime_profile(DIGEST)
    runner = DockerTestRunner(profile)
    artifacts = {"app.go": "package app\n"}
    digest = workspace_digest(SOURCE, artifacts)
    plan = build_go_execution_plan(profile, artifacts, source_revision=SOURCE, workspace=digest)
    captured: list[str] = []

    monkeypatch.setattr("ai.execution.docker_runner.shutil.which", lambda _: "docker")
    monkeypatch.setattr("ai.execution.docker_runner.subprocess.run", _docker_run_result)
    _workspace_temp(monkeypatch)

    def popen(args, **kwargs):
        captured.extend(args)
        return FakeProcess()

    monkeypatch.setattr("ai.execution.docker_runner.subprocess.Popen", popen)
    result = _run(runner, artifacts, plan, digest)[0]
    assert result.status == "passed"
    assert any(item.startswith("type=volume,source=devpilot-testing-scratch-") for item in captured)
    assert "GOPROXY=off" in captured
    assert "GOSUMDB=off" in captured


def test_scratch_volume_is_attempt_scoped_exec_policy_and_removed(monkeypatch):
    profile = go_runtime_profile(DIGEST)
    artifacts = {"app.go": "package app\n"}
    digest = workspace_digest(SOURCE, artifacts)
    plan = build_go_execution_plan(profile, artifacts, source_revision=SOURCE, workspace=digest)
    calls: list[list[str]] = []

    monkeypatch.setattr("ai.execution.docker_runner.shutil.which", lambda _: "docker")
    def run(args, **kwargs):
        calls.append(args)
        return _docker_run_result(args, **kwargs)
    monkeypatch.setattr("ai.execution.docker_runner.subprocess.run", run)
    _workspace_temp(monkeypatch)
    monkeypatch.setattr(
        "ai.execution.docker_runner.subprocess.Popen",
        lambda *args, **kwargs: FakeProcess(),
    )

    result = _run(DockerTestRunner(profile), artifacts, plan, digest)[0]
    create = next(args for args in calls if args[:3] == ["docker", "volume", "create"])
    remove = next(args for args in calls if args[:3] == ["docker", "volume", "rm"])
    assert (
        f"o=size={profile.limits.tmpfs_size},exec,nosuid,nodev,mode=1770,uid=65532,gid=65532"
        in create
    )
    assert create[-1] == remove[-1]
    assert create[-1].startswith("devpilot-testing-scratch-")
    assert result.cleanup_succeeded is True
    keeper = next(args for args in calls if args[:3] == ["docker", "run", "--detach"])
    assert "--rm" in keeper
    assert keeper[keeper.index("--entrypoint") + 1] == "/bin/sleep"
    assert keeper[-1] == "180"
    assert not any("/workspace" in arg for arg in keeper)
    assert any(arg.endswith("target=/scratch,volume-nocopy,readonly") for arg in keeper)
    keeper_name = keeper[keeper.index("--name") + 1]
    assert ["docker", "rm", "-f", keeper_name] in calls
    assert calls.index(["docker", "rm", "-f", keeper_name]) < calls.index(remove)


def test_go_count_parser_ignores_non_object_json_and_malformed_lines():
    from ai.execution.docker_runner import _go_test_counts
    assert _go_test_counts('null\n[]\n42\n"text"\nbroken\n') == (None, None, None)
    assert _go_test_counts('null\n{"Action":"pass","Test":"TestA"}\n[]\n'
                           '{"Action":"skip","Test":"TestB"}\n') == (1, 0, 1)


def test_runner_refuses_local_image_digest_mismatch(monkeypatch):
    runner = DockerTestRunner(python_runtime_profile(DIGEST))
    monkeypatch.setattr("ai.execution.docker_runner.shutil.which", lambda _: "docker")
    monkeypatch.setattr(
        "ai.execution.docker_runner.subprocess.run",
        lambda args, **kwargs: subprocess.CompletedProcess(
            args, 0, stdout=("sha256:" + "b" * 64).encode(), stderr=b""
        ),
    )
    artifacts = {"app.py": "value = 1\n"}

    with pytest.raises(DockerExecutionError, match="digest does not match"):
        plan, digest = _bound_plan(runner.profile, artifacts)
        _run(runner, artifacts, plan, digest)


@pytest.mark.parametrize("path", ["src/.git/config", "nested/.env.local", "lib/.ssh/key", "x/.github/workflows/a.yml"])
def test_runner_rejects_protected_paths_at_every_depth(path):
    runner = DockerTestRunner(python_runtime_profile(DIGEST))
    with pytest.raises(DockerExecutionError, match="Protected files"):
        runner._stage(Path.cwd(), {path: "secret"})


def test_cancellation_before_start_is_scoped_and_does_not_spawn(monkeypatch):
    runner = DockerTestRunner(python_runtime_profile(DIGEST))
    artifacts = {"app.py": "value = 1\n"}
    plan, digest = _bound_plan(runner.profile, artifacts)
    cancellation = RunnerCancellation.create()
    cancellation.cancel()

    monkeypatch.setattr("ai.execution.docker_runner.shutil.which", lambda _: "docker")
    monkeypatch.setattr("ai.execution.docker_runner.subprocess.run", _docker_run_result)
    _workspace_temp(monkeypatch)
    monkeypatch.setattr(
        "ai.execution.docker_runner.subprocess.Popen",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("container spawned")),
    )

    result = _run(runner, artifacts, plan, digest, cancellation=cancellation)[0]
    assert result.status == "cancelled"
    assert result.phase == "compilation"


def test_timeout_kills_and_cleans_exact_attempt_container(monkeypatch):
    runner = DockerTestRunner(
        python_runtime_profile(DIGEST), RunnerLimits(timeout_seconds=0)
    )
    artifacts = {"app.py": "value = 1\n"}
    plan, digest = _bound_plan(runner.profile, artifacts)
    calls: list[list[str]] = []

    monkeypatch.setattr("ai.execution.docker_runner.shutil.which", lambda _: "docker")

    def run(args, **kwargs):
        calls.append(args)
        return _docker_run_result(args, **kwargs)

    monkeypatch.setattr("ai.execution.docker_runner.subprocess.run", run)
    _workspace_temp(monkeypatch)
    monkeypatch.setattr(
        "ai.execution.docker_runner.subprocess.Popen",
        lambda *args, **kwargs: FakeProcess(exit_code=None),
    )
    result = _run(runner, artifacts, plan, digest)[0]

    assert result.status == "timed_out"
    kill_name = next(args[2] for args in calls if args[:2] == ["docker", "kill"])
    remove_name = next(args[3] for args in calls if args[:3] == ["docker", "rm", "-f"])
    assert kill_name == remove_name
    assert result.cleanup_attempted is True
    assert result.cleanup_succeeded is True


def test_output_truncation_records_original_byte_count(monkeypatch):
    runner = DockerTestRunner(
        python_runtime_profile(DIGEST), RunnerLimits(max_output_bytes=10)
    )
    artifacts = {"app.py": "value = 1\n"}
    plan, digest = _bound_plan(runner.profile, artifacts)

    monkeypatch.setattr("ai.execution.docker_runner.shutil.which", lambda _: "docker")
    monkeypatch.setattr("ai.execution.docker_runner.subprocess.run", _docker_run_result)
    _workspace_temp(monkeypatch)
    monkeypatch.setattr(
        "ai.execution.docker_runner.subprocess.Popen",
        lambda *args, **kwargs: FakeProcess(b"abcdefghijklmnopqrstuvwxyz"),
    )
    result = _run(runner, artifacts, plan, digest)[0]

    assert result.output_truncated is True
    assert result.output_bytes == 26
    assert "output truncated" in result.output


def test_terminal_completion_wins_over_near_simultaneous_cancellation(monkeypatch):
    runner = DockerTestRunner(python_runtime_profile(DIGEST))
    artifacts = {"app.py": "value = 1\n"}
    plan, digest = _bound_plan(runner.profile, artifacts)
    cancellation = RunnerCancellation.create()

    monkeypatch.setattr("ai.execution.docker_runner.shutil.which", lambda _: "docker")
    monkeypatch.setattr("ai.execution.docker_runner.subprocess.run", _docker_run_result)
    _workspace_temp(monkeypatch)
    monkeypatch.setattr(
        "ai.execution.docker_runner.subprocess.Popen",
        lambda *args, **kwargs: CompletingProcess(cancellation),
    )
    result = _run(runner, artifacts, plan, digest, cancellation=cancellation)[0]

    assert cancellation.requested is True
    assert result.status == "passed"


def test_cleanup_failure_is_recorded_without_hiding_command_result(monkeypatch):
    runner = DockerTestRunner(python_runtime_profile(DIGEST))
    artifacts = {"app.py": "value = 1\n"}
    plan, digest = _bound_plan(runner.profile, artifacts)

    def run(args, **kwargs):
        if args[:3] == ["docker", "image", "inspect"]:
            return subprocess.CompletedProcess(args, 0, stdout=(DIGEST + "\n").encode(), stderr=b"")
        if args[:2] == ["docker", "rm"]:
            return subprocess.CompletedProcess(args, 1, stdout=b"", stderr=b"daemon unavailable")
        return _docker_run_result(args, **kwargs)

    monkeypatch.setattr("ai.execution.docker_runner.shutil.which", lambda _: "docker")
    monkeypatch.setattr("ai.execution.docker_runner.subprocess.run", run)
    monkeypatch.setattr(
        "ai.execution.docker_runner.subprocess.Popen",
        lambda *args, **kwargs: FakeProcess(),
    )
    _workspace_temp(monkeypatch)
    result = _run(runner, artifacts, plan, digest)[0]

    assert result.status == "passed"
    assert result.cleanup_attempted is True
    assert result.cleanup_succeeded is False
    assert result.cleanup_error


def test_scratch_volume_cleanup_failure_is_recorded(monkeypatch):
    runner = DockerTestRunner(python_runtime_profile(DIGEST))
    artifacts = {"app.py": "value = 1\n"}
    plan, digest = _bound_plan(runner.profile, artifacts)

    def run(args, **kwargs):
        if args[:3] == ["docker", "volume", "rm"]:
            return subprocess.CompletedProcess(args, 1, stdout=b"", stderr=b"volume busy")
        return _docker_run_result(args, **kwargs)

    monkeypatch.setattr("ai.execution.docker_runner.shutil.which", lambda _: "docker")
    monkeypatch.setattr("ai.execution.docker_runner.subprocess.run", run)
    monkeypatch.setattr(
        "ai.execution.docker_runner.subprocess.Popen",
        lambda *args, **kwargs: FakeProcess(),
    )
    _workspace_temp(monkeypatch)
    result = _run(runner, artifacts, plan, digest)[0]

    assert result.status == "passed"
    assert result.cleanup_succeeded is False
    assert "scratch volume" in (result.cleanup_error or "")


def test_custom_entry_point_exit_success_does_not_fabricate_test_counts(monkeypatch):
    profile = java_runtime_profile(DIGEST)
    runner = DockerTestRunner(profile)
    artifacts = {
        "ValueTest.java": "public class ValueTest { public static void main(String[] args) {} }",
    }
    digest = workspace_digest(SOURCE, artifacts)
    plan = build_java_execution_plan(profile, artifacts, source_revision=SOURCE, workspace=digest)
    outputs = iter((b"", b"1 passed\n"))

    monkeypatch.setattr("ai.execution.docker_runner.shutil.which", lambda _: "docker")
    monkeypatch.setattr("ai.execution.docker_runner.subprocess.run", _docker_run_result)
    monkeypatch.setattr(
        "ai.execution.docker_runner.subprocess.Popen",
        lambda *args, **kwargs: FakeProcess(next(outputs)),
    )
    _workspace_temp(monkeypatch)
    result = _run(runner, artifacts, plan, digest)[-1]

    assert result.phase == "java_test"
    assert result.status == "passed"
    assert result.passed_count is None
    assert result.failed_count is None
    assert result.skipped_count is None
