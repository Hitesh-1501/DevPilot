"""Server-owned runtime profiles and deterministic execution plans."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Literal, Mapping


Language = Literal["python", "javascript", "typescript"]
Phase = Literal["compilation", "pytest", "syntax", "node_test", "typecheck"]

PYTHON_PROFILE_ID = "python-pytest"
JAVASCRIPT_PROFILE_ID = "javascript-node"
TYPESCRIPT_PROFILE_ID = "typescript-tsc"
PROFILE_VERSION = "1"
IMMUTABLE_IMAGE_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")


class RuntimeProfileConfigurationError(ValueError):
    """Raised when an administrator has not configured a trusted profile."""


class ExecutionPlanError(ValueError):
    """Raised when verified files cannot form a safe deterministic plan."""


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
    max_commands: int = 14


@dataclass(frozen=True)
class ExecutionStep:
    phase: Phase
    argv: tuple[str, ...]
    selected_files: tuple[str, ...] = ()


@dataclass(frozen=True)
class RuntimeProfile:
    profile_id: str
    version: str
    language: Language
    image_digest: str
    toolchain: str
    supported_suffixes: tuple[str, ...]
    phases: tuple[Phase, ...]
    working_directory: str
    tests_supported: bool
    dependency_policy: Literal["preinstalled_only"]
    limits: RunnerLimits


@dataclass(frozen=True)
class ExecutionPlan:
    profile_id: str
    profile_version: str
    language: Language
    image_digest: str
    source_revision: str
    workspace_digest: str
    steps: tuple[ExecutionStep, ...]


@dataclass(frozen=True)
class LanguageDetection:
    language: str
    files: tuple[str, ...]
    config_files: tuple[str, ...]
    profile_id: str | None
    reason: str
    supported: bool
    eligible_phases: tuple[str, ...]


def _profile(*, profile_id: str, language: Language, image_digest: str | None,
             toolchain: str, suffixes: tuple[str, ...], phases: tuple[Phase, ...],
             tests_supported: bool, max_commands: int) -> RuntimeProfile:
    normalized = (image_digest or "").strip().lower()
    if not IMMUTABLE_IMAGE_PATTERN.fullmatch(normalized):
        raise RuntimeProfileConfigurationError(
            f"{profile_id} requires an administrator-verified sha256 image ID; "
            "mutable tags and missing digests are not allowed."
        )
    return RuntimeProfile(
        profile_id=profile_id, version=PROFILE_VERSION, language=language,
        image_digest=normalized, toolchain=toolchain, supported_suffixes=suffixes,
        phases=phases, working_directory="/workspace", tests_supported=tests_supported,
        dependency_policy="preinstalled_only", limits=RunnerLimits(max_commands=max_commands),
    )


def python_runtime_profile(image_digest: str | None) -> RuntimeProfile:
    return _profile(profile_id=PYTHON_PROFILE_ID, language="python", image_digest=image_digest,
                    toolchain="CPython 3.13 / pytest 8.3.4", suffixes=(".py",),
                    phases=("compilation", "pytest"), tests_supported=True, max_commands=2)


def javascript_runtime_profile(image_digest: str | None) -> RuntimeProfile:
    return _profile(profile_id=JAVASCRIPT_PROFILE_ID, language="javascript", image_digest=image_digest,
                    toolchain="Node.js 22.14.0", suffixes=(".js", ".mjs", ".cjs"),
                    phases=("syntax", "node_test"), tests_supported=True, max_commands=13)


def typescript_runtime_profile(image_digest: str | None) -> RuntimeProfile:
    return _profile(profile_id=TYPESCRIPT_PROFILE_ID, language="typescript", image_digest=image_digest,
                    toolchain="TypeScript 5.6.3", suffixes=(".ts", ".tsx"),
                    phases=("typecheck",), tests_supported=False, max_commands=1)


def workspace_digest(source_revision: str, artifacts: Mapping[str, str]) -> str:
    payload = json.dumps({"source_revision": source_revision.lower(), "files": dict(artifacts)},
                         sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def detect_languages(artifacts: Mapping[str, str], changed_files: list[str]) -> tuple[LanguageDetection, ...]:
    changed = tuple(sorted(path for path in changed_files if path in artifacts))
    detections: list[LanguageDetection] = []
    definitions = (
        ("python", (".py",), PYTHON_PROFILE_ID, ("compilation", "pytest")),
        ("javascript", (".js", ".mjs", ".cjs"), JAVASCRIPT_PROFILE_ID, ("syntax", "node_test")),
        ("typescript", (".ts", ".tsx"), TYPESCRIPT_PROFILE_ID, ("typecheck",)),
    )
    for language, suffixes, profile_id, phases in definitions:
        files = tuple(path for path in changed if path.endswith(suffixes))
        if files:
            configs = ("tsconfig.json",) if language == "typescript" and "tsconfig.json" in artifacts else ()
            reason = f"Detected from {len(files)} verified staged {language} file(s)."
            if language == "javascript":
                reason += " Module mode is resolved from .mjs/.cjs or the nearest staged package.json for .js."
            detections.append(LanguageDetection(
                language=language, files=files, config_files=configs, profile_id=profile_id,
                reason=reason,
                supported=True, eligible_phases=phases,
            ))
    suffixes = {".kt": "kotlin", ".kts": "kotlin", ".java": "java", ".go": "go",
                ".rs": "rust", ".c": "c", ".h": "c", ".cc": "cpp", ".cpp": "cpp", ".hpp": "cpp"}
    unsupported: dict[str, list[str]] = {}
    for path in changed:
        language = suffixes.get(PurePosixPath(path).suffix.lower())
        if language:
            unsupported.setdefault(language, []).append(path)
    for language in sorted(unsupported):
        detections.append(LanguageDetection(
            language=language, files=tuple(unsupported[language]), config_files=(), profile_id=None,
            reason="No approved server-owned runtime profile is configured for this language.",
            supported=False, eligible_phases=(),
        ))
    return tuple(detections)


def _plan(profile: RuntimeProfile, source_revision: str, digest: str,
          steps: list[ExecutionStep]) -> ExecutionPlan:
    if len(steps) > profile.limits.max_commands:
        raise ExecutionPlanError(f"{profile.profile_id} exceeds its command budget.")
    return ExecutionPlan(profile.profile_id, profile.version, profile.language, profile.image_digest,
                         source_revision.lower(), digest, tuple(steps))


def build_python_execution_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *,
                                source_revision: str = "", workspace: str = "") -> ExecutionPlan:
    if profile.profile_id != PYTHON_PROFILE_ID or profile.language != "python":
        raise RuntimeProfileConfigurationError("The Python planner requires the approved Python profile.")
    paths = sorted(path for path in artifacts if path.endswith(".py"))
    steps: list[ExecutionStep] = []
    if paths:
        steps.append(ExecutionStep("compilation", ("python", "-m", "compileall", "-q", ".")))
        tests = tuple(path for path in paths if PurePosixPath(path).name.startswith("test_")
                      or PurePosixPath(path).name.endswith("_test.py"))[:12]
        if tests:
            steps.append(ExecutionStep("pytest", ("python", "-m", "pytest", "-q", "-p", "no:cacheprovider", *tests), tests))
    return _plan(profile, source_revision, workspace, steps)


def build_javascript_execution_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *,
                                    source_revision: str = "", workspace: str = "") -> ExecutionPlan:
    if profile.profile_id != JAVASCRIPT_PROFILE_ID or profile.language != "javascript":
        raise RuntimeProfileConfigurationError("The JavaScript planner requires the approved JavaScript profile.")
    paths = sorted(path for path in artifacts if path.endswith(profile.supported_suffixes))[:12]
    for path in paths:
        if path.endswith(".js"):
            parent = PurePosixPath(path).parent
            candidates = []
            while str(parent) != ".":
                candidates.append(str(parent / "package.json"))
                parent = parent.parent
            candidates.append("package.json")
            package_path = next((candidate for candidate in candidates if candidate in artifacts), None)
            if package_path:
                try:
                    package = json.loads(artifacts[package_path])
                except (TypeError, json.JSONDecodeError) as error:
                    raise ExecutionPlanError(f"The staged {package_path} must be valid JSON.") from error
                module_type = package.get("type", "commonjs") if isinstance(package, dict) else None
                if module_type not in {"module", "commonjs"}:
                    raise ExecutionPlanError(f"The staged {package_path} has an unsupported module type.")
    steps = [ExecutionStep("syntax", ("node", "--check", path), (path,)) for path in paths]
    tests = tuple(path for path in paths if re.search(r"(?:^|[./_-])(?:test|spec)(?:[._-]|$)", path, re.I))[:8]
    if tests:
        steps.append(ExecutionStep("node_test", ("node", "--test", "--test-reporter=tap", *tests), tests))
    return _plan(profile, source_revision, workspace, steps)


_UNSAFE_TSC_ROOT = {"extends", "references"}
_UNSAFE_TSC_OPTIONS = {"baseUrl", "paths", "typeRoots", "types", "plugins", "outDir", "rootDir", "tsBuildInfoFile"}


def _validate_tsconfig(artifacts: Mapping[str, str]) -> tuple[str, ...]:
    raw = artifacts.get("tsconfig.json")
    if raw is None:
        raise ExecutionPlanError("TypeScript validation requires an approved staged tsconfig.json.")
    try:
        config = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as error:
        raise ExecutionPlanError("The staged tsconfig.json must be valid bounded JSON.") from error
    if not isinstance(config, dict):
        raise ExecutionPlanError("The staged tsconfig.json root must be an object.")
    unsafe_root = _UNSAFE_TSC_ROOT.intersection(config)
    if unsafe_root:
        raise ExecutionPlanError(f"Unsupported tsconfig field: {sorted(unsafe_root)[0]}.")
    if "include" in config or "exclude" in config:
        raise ExecutionPlanError("TypeScript include/exclude globs are unsupported; use an explicit files list.")
    options = config.get("compilerOptions") or {}
    if not isinstance(options, dict):
        raise ExecutionPlanError("tsconfig compilerOptions must be an object.")
    unsafe_options = _UNSAFE_TSC_OPTIONS.intersection(options)
    if unsafe_options:
        raise ExecutionPlanError(f"Unsupported tsconfig compiler option: {sorted(unsafe_options)[0]}.")
    files = config.get("files")
    if not isinstance(files, list) or not files:
        raise ExecutionPlanError("TypeScript validation requires an explicit non-empty files list.")
    validated: list[str] = []
    for value in files:
        if not isinstance(value, str):
            raise ExecutionPlanError("Every tsconfig files entry must be a string.")
        path = PurePosixPath(value.replace("\\", "/"))
        if path.is_absolute() or ".." in path.parts or str(path) not in artifacts:
            raise ExecutionPlanError(f"tsconfig file '{value}' is outside the approved workspace.")
        if path.suffix not in {".ts", ".tsx"}:
            raise ExecutionPlanError(f"tsconfig file '{value}' is not an approved TypeScript source.")
        validated.append(str(path))
    if len(validated) > 12:
        raise ExecutionPlanError("The TypeScript files list exceeds the 12-file bound.")
    selected = tuple(sorted(set(validated)))
    staged_typescript = tuple(sorted(path for path in artifacts if path.endswith((".ts", ".tsx"))))
    if selected != staged_typescript:
        raise ExecutionPlanError(
            "tsconfig files must enumerate every staged TypeScript source so compiler reads remain explicit."
        )
    return selected


def build_typescript_execution_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *,
                                    source_revision: str = "", workspace: str = "") -> ExecutionPlan:
    if profile.profile_id != TYPESCRIPT_PROFILE_ID or profile.language != "typescript":
        raise RuntimeProfileConfigurationError("The TypeScript planner requires the approved TypeScript profile.")
    paths = sorted(path for path in artifacts if path.endswith(profile.supported_suffixes))
    if not paths:
        return _plan(profile, source_revision, workspace, [])
    selected = _validate_tsconfig(artifacts)
    return _plan(profile, source_revision, workspace, [ExecutionStep(
        "typecheck", ("tsc", "--noEmit", "--pretty", "false", "--incremental", "false", "--project", "tsconfig.json"), selected,
    )])


def build_execution_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *,
                         source_revision: str = "", workspace: str = "") -> ExecutionPlan:
    return {"python": build_python_execution_plan, "javascript": build_javascript_execution_plan,
            "typescript": build_typescript_execution_plan}[profile.language](
        profile, artifacts, source_revision=source_revision, workspace=workspace)
