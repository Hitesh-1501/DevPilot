"""Fail-closed Docker runner for small, server-selected validation commands."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ai.agents.post_change_schemas import TestCommandResult


class DockerExecutionError(Exception):
    pass


@dataclass(frozen=True)
class RunnerLimits:
    timeout_seconds: int = 30
    memory: str = "256m"
    cpus: str = "0.50"
    pids: int = 64
    tmpfs_size: str = "16m"
    max_files: int = 20
    max_artifact_bytes: int = 2 * 1024 * 1024
    max_output_bytes: int = 20_000


class DockerTestRunner:
    """Run fixed argv commands in a disposable, network-disabled container."""

    def __init__(self, image: str, limits: RunnerLimits | None = None) -> None:
        if not image or any(character.isspace() for character in image):
            raise DockerExecutionError("A valid immutable test-runner image name is required.")
        self.image = image
        self.limits = limits or RunnerLimits()

    @staticmethod
    def _safe_path(value: str) -> PurePosixPath:
        path = PurePosixPath(value.replace("\\", "/"))
        if path.is_absolute() or not path.parts or any(part in {"", ".", ".."} for part in path.parts):
            raise DockerExecutionError("Test artifact path is unsafe.")
        if path.parts[0].casefold() in {".git", ".ssh", ".aws", ".github"} or path.name.casefold().startswith(".env"):
            raise DockerExecutionError("Protected files cannot enter the test runner.")
        return path

    def _stage(self, root: Path, artifacts: dict[str, str]) -> None:
        if not artifacts or len(artifacts) > self.limits.max_files:
            raise DockerExecutionError("Test artifacts are empty or exceed the file limit.")
        total = sum(len(content.encode("utf-8")) for content in artifacts.values())
        if total > self.limits.max_artifact_bytes:
            raise DockerExecutionError("Test artifacts exceed the byte limit.")
        seen: set[str] = set()
        for raw_path, content in artifacts.items():
            if not isinstance(content, str):
                raise DockerExecutionError("Test artifacts must contain UTF-8 text.")
            path = self._safe_path(raw_path)
            folded = path.as_posix().casefold()
            if folded in seen:
                raise DockerExecutionError("Duplicate test artifact paths are not allowed.")
            seen.add(folded)
            target = root.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="")

    @staticmethod
    def _validate_command(command: list[str], artifacts: dict[str, str]) -> None:
        allowed_compile = command == ["python", "-m", "compileall", "-q", "."]
        test_paths = [
            path for path in artifacts
            if path.endswith(".py") and (
                PurePosixPath(path).name.startswith("test_")
                or PurePosixPath(path).name.endswith("_test.py")
            )
        ]
        allowed_pytest = (
            len(command) >= 5
            and command[:5] == ["python", "-m", "pytest", "-q", "-p"]
            and len(command) >= 7
            and command[5] == "no:cacheprovider"
            and command[6:]
            and set(command[6:]).issubset(set(test_paths))
        )
        allowed_node_check = (
            len(command) == 3
            and command[:2] == ["node", "--check"]
            and command[2] in artifacts
            and command[2].endswith((".js", ".mjs", ".cjs"))
        )
        allowed_typescript = (
            command == [
                "tsc", "--noEmit", "--pretty", "false", "--incremental", "false",
                "--project", "tsconfig.json",
            ]
            and "tsconfig.json" in artifacts
        )
        if not (allowed_compile or allowed_pytest or allowed_node_check or allowed_typescript):
            raise DockerExecutionError("The requested test command is not allowlisted.")

    @staticmethod
    def _docker_environment() -> dict[str, str]:
        return {
            key: value for key, value in os.environ.items()
            if key.upper() in {"PATH", "PATHEXT", "SYSTEMROOT", "COMSPEC", "DOCKER_HOST", "DOCKER_CONTEXT"}
        }

    def run(self, artifacts: dict[str, str], commands: list[list[str]]) -> list[TestCommandResult]:
        if not commands or len(commands) > 4:
            raise DockerExecutionError("One to four server-selected commands are required.")
        for command in commands:
            self._validate_command(command, artifacts)
        if shutil.which("docker") is None:
            raise DockerExecutionError("Docker CLI is unavailable.")

        results: list[TestCommandResult] = []
        with tempfile.TemporaryDirectory(prefix="devpilot-test-") as directory:
            root = Path(directory)
            self._stage(root, artifacts)
            for command in commands:
                result = self._run_one(root, command)
                results.append(result)
                if result.status != "passed":
                    break
        return results

    def _run_one(self, root: Path, command: list[str]) -> TestCommandResult:
        name = f"devpilot-test-{uuid.uuid4().hex}"
        mount_source = str(root.resolve())
        docker_command = [
            "docker", "run", "--name", name, "--rm", "--log-driver", "none",
            "--network", "none", "--read-only", "--user", "65532:65532",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--pids-limit", str(self.limits.pids), "--memory", self.limits.memory,
            "--cpus", self.limits.cpus,
            "--tmpfs", f"/tmp:rw,noexec,nosuid,size={self.limits.tmpfs_size}",
            "--mount", f"type=bind,source={mount_source},target=/workspace,readonly",
            "--workdir", "/workspace", "--env", "PYTHONPYCACHEPREFIX=/tmp/pycache",
            self.image, *command,
        ]
        started = time.monotonic()
        process: subprocess.Popen[bytes] | None = None
        output = bytearray()
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        def drain() -> None:
            assert process and process.stdout
            while chunk := process.stdout.read(4096):
                remaining = self.limits.max_output_bytes - len(output)
                if remaining > 0:
                    output.extend(chunk[:remaining])

        try:
            process = subprocess.Popen(
                docker_command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL, env=self._docker_environment(), creationflags=creationflags,
            )
            reader = threading.Thread(target=drain, daemon=True)
            reader.start()
            try:
                exit_code = process.wait(timeout=self.limits.timeout_seconds)
                status = "passed" if exit_code == 0 else "failed"
            except subprocess.TimeoutExpired:
                try:
                    subprocess.run(
                        ["docker", "kill", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        timeout=10, env=self._docker_environment(), creationflags=creationflags,
                    )
                except (OSError, subprocess.SubprocessError):
                    # The forced removal below is a second bounded cleanup path.
                    pass
                exit_code = None
                status = "timed_out"
            reader.join(timeout=5)
        finally:
            try:
                subprocess.run(
                    ["docker", "rm", "-f", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    timeout=10, env=self._docker_environment(), creationflags=creationflags,
                )
            except (OSError, subprocess.SubprocessError):
                # Preserve the command result/original exception; Docker --rm and
                # the unique name make a later cleanup attempt safe.
                pass
        text = output.decode("utf-8", errors="replace")
        if len(output) == self.limits.max_output_bytes:
            text += "\n[output truncated by DevPilot]"
        passed_count = _summary_count(text, "passed")
        failed_count = _summary_count(text, "failed")
        skipped_count = _summary_count(text, "skipped")
        return TestCommandResult(
            command=" ".join(command), status=status, exit_code=exit_code,
            duration_ms=int((time.monotonic() - started) * 1000), output=text,
            passed_count=passed_count, failed_count=failed_count,
            skipped_count=skipped_count,
        )


def _summary_count(output: str, label: str) -> int | None:
    matches = re.findall(rf"(?<!\w)(\d+)\s+{label}(?!\w)", output, flags=re.IGNORECASE)
    return int(matches[-1]) if matches else None
