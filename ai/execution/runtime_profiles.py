"""Server-owned runtime profiles and deterministic execution plans."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Literal, Mapping


PYTHON_PROFILE_ID = "python-pytest"
PYTHON_PROFILE_VERSION = "1"
IMMUTABLE_IMAGE_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")


class RuntimeProfileConfigurationError(ValueError):
    """Raised when an administrator has not configured a trusted profile."""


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
    max_commands: int = 2


@dataclass(frozen=True)
class ExecutionStep:
    phase: Literal["compilation", "pytest"]
    argv: tuple[str, ...]
    selected_files: tuple[str, ...] = ()


@dataclass(frozen=True)
class RuntimeProfile:
    profile_id: str
    version: str
    language: Literal["python"]
    image_digest: str
    supported_suffixes: tuple[str, ...]
    phases: tuple[Literal["compilation", "pytest"], ...]
    working_directory: str
    tests_supported: bool
    dependency_policy: Literal["preinstalled_only"]
    limits: RunnerLimits


@dataclass(frozen=True)
class ExecutionPlan:
    profile_id: str
    profile_version: str
    image_digest: str
    steps: tuple[ExecutionStep, ...]


def python_runtime_profile(image_digest: str | None) -> RuntimeProfile:
    """Return the only Batch B profile after strict administrator validation."""

    normalized = (image_digest or "").strip().lower()
    if not IMMUTABLE_IMAGE_PATTERN.fullmatch(normalized):
        raise RuntimeProfileConfigurationError(
            "TEST_RUNNER_IMAGE_DIGEST must be an administrator-verified sha256 image ID; "
            "mutable tags and missing digests are not allowed."
        )
    return RuntimeProfile(
        profile_id=PYTHON_PROFILE_ID,
        version=PYTHON_PROFILE_VERSION,
        language="python",
        image_digest=normalized,
        supported_suffixes=(".py",),
        phases=("compilation", "pytest"),
        working_directory="/workspace",
        tests_supported=True,
        dependency_policy="preinstalled_only",
        limits=RunnerLimits(),
    )


def build_python_execution_plan(
    profile: RuntimeProfile,
    artifacts: Mapping[str, str],
) -> ExecutionPlan:
    """Build exact argv from verified staged evidence; repository content supplies no argv."""

    if profile.profile_id != PYTHON_PROFILE_ID or profile.language != "python":
        raise RuntimeProfileConfigurationError("The Python planner requires the approved Python profile.")
    python_paths = sorted(path for path in artifacts if path.endswith(".py"))
    steps: list[ExecutionStep] = []
    if python_paths:
        steps.append(ExecutionStep(
            phase="compilation",
            argv=("python", "-m", "compileall", "-q", "."),
        ))
        test_paths = tuple(
            path for path in python_paths
            if PurePosixPath(path).name.startswith("test_")
            or PurePosixPath(path).name.endswith("_test.py")
        )[:12]
        if test_paths:
            steps.append(ExecutionStep(
                phase="pytest",
                argv=("python", "-m", "pytest", "-q", "-p", "no:cacheprovider", *test_paths),
                selected_files=test_paths,
            ))
    if len(steps) > profile.limits.max_commands:
        raise RuntimeProfileConfigurationError("The generated plan exceeds the profile command limit.")
    return ExecutionPlan(
        profile_id=profile.profile_id,
        profile_version=profile.version,
        image_digest=profile.image_digest,
        steps=tuple(steps),
    )
