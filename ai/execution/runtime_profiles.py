"""Server-owned runtime profiles and deterministic execution plans."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Literal, Mapping


Language = Literal["python", "javascript", "typescript", "java", "kotlin", "go", "rust", "c", "cpp"]
Phase = Literal[
    "compilation", "pytest", "syntax", "node_test", "typecheck", "typescript_test",
    "java_test", "kotlin_test", "go_test", "rust_test", "c_test", "cpp_test",
]

PYTHON_PROFILE_ID = "python-pytest"
JAVASCRIPT_PROFILE_ID = "javascript-node"
TYPESCRIPT_PROFILE_ID = "typescript-tsc"
JAVA_PROFILE_ID = "java-javac"
KOTLIN_PROFILE_ID = "kotlin-jvm-kotlinc"
GO_PROFILE_ID = "go-toolchain"
RUST_PROFILE_ID = "rust-rustc"
C_PROFILE_ID = "c-gcc"
CPP_PROFILE_ID = "cpp-gxx"
PROFILE_VERSION = "1"
IMMUTABLE_IMAGE_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")


class RuntimeProfileConfigurationError(ValueError):
    """Raised when an administrator has not configured a trusted profile."""


class ExecutionPlanError(ValueError):
    """Raised when verified files cannot form a safe deterministic plan."""

    def __init__(self, message: str, *, reason_code: str = "invalid_configuration") -> None:
        super().__init__(message)
        self.reason_code = reason_code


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
    environment: tuple[tuple[str, str], ...] = ()
    scratch_execution: bool = False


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
             tests_supported: bool, max_commands: int,
             environment: tuple[tuple[str, str], ...] = (), scratch_execution: bool = False,
             timeout_seconds: int = 30, tmpfs_size: str = "16m", cpus: str = "0.50") -> RuntimeProfile:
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
        dependency_policy="preinstalled_only", limits=RunnerLimits(
            max_commands=max_commands, timeout_seconds=timeout_seconds, tmpfs_size=tmpfs_size,
            cpus=cpus,
        ),
        environment=environment, scratch_execution=scratch_execution,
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
                    toolchain="TypeScript 5.6.3 / Node.js 22.14.0", suffixes=(".ts", ".tsx"),
                    phases=("typecheck", "compilation", "typescript_test"),
                    tests_supported=True, max_commands=6)


def java_runtime_profile(image_digest: str | None) -> RuntimeProfile:
    return _profile(profile_id=JAVA_PROFILE_ID, language="java", image_digest=image_digest,
                    toolchain="OpenJDK javac 21.0.6", suffixes=(".java",),
                    phases=("compilation", "java_test"), tests_supported=True, max_commands=5,
                    environment=(("HOME", "/tmp"),))


def kotlin_runtime_profile(image_digest: str | None) -> RuntimeProfile:
    return _profile(profile_id=KOTLIN_PROFILE_ID, language="kotlin", image_digest=image_digest,
                    toolchain="Kotlin/JVM kotlinc 2.1.10 / JDK 21.0.6", suffixes=(".kt",),
                    phases=("compilation", "kotlin_test"), tests_supported=True, max_commands=5,
                    environment=(("HOME", "/tmp"),))


def go_runtime_profile(image_digest: str | None) -> RuntimeProfile:
    return _profile(profile_id=GO_PROFILE_ID, language="go", image_digest=image_digest,
                    toolchain="Go 1.24.1", suffixes=(".go",),
                    phases=("compilation", "go_test"), tests_supported=True, max_commands=2,
                    environment=(("GOCACHE", "/scratch/go-cache"), ("GOMODCACHE", "/scratch/go-mod-cache"),
                                 ("GOENV", "off"), ("GOWORK", "off"), ("GOTOOLCHAIN", "local"),
                                 ("GO111MODULE", "off"),
                                 ("GOMAXPROCS", "2"), ("GOFLAGS", "-p=1"),
                                 ("GOPROXY", "off"), ("GOSUMDB", "off"), ("CGO_ENABLED", "0"),
                                 ("HOME", "/tmp"), ("TMPDIR", "/scratch")), scratch_execution=True,
                    timeout_seconds=60, tmpfs_size="128m", cpus="1.0")


def rust_runtime_profile(image_digest: str | None) -> RuntimeProfile:
    return _profile(profile_id=RUST_PROFILE_ID, language="rust", image_digest=image_digest,
                    toolchain="rustc 1.85.0", suffixes=(".rs",), phases=("compilation", "rust_test"),
                    tests_supported=True, max_commands=2,
                    environment=(("HOME", "/tmp"), ("TMPDIR", "/scratch")), scratch_execution=True)


def c_runtime_profile(image_digest: str | None) -> RuntimeProfile:
    return _profile(profile_id=C_PROFILE_ID, language="c", image_digest=image_digest,
                    toolchain="GCC 14.2.0 / C17", suffixes=(".c",), phases=("compilation", "c_test"),
                    tests_supported=True, max_commands=4,
                    environment=(("HOME", "/tmp"), ("TMPDIR", "/scratch")), scratch_execution=True)


def cpp_runtime_profile(image_digest: str | None) -> RuntimeProfile:
    return _profile(profile_id=CPP_PROFILE_ID, language="cpp", image_digest=image_digest,
                    toolchain="G++ 14.2.0 / C++20", suffixes=(".cc", ".cpp", ".cxx"),
                    phases=("compilation", "cpp_test"), tests_supported=True, max_commands=4,
                    environment=(("HOME", "/tmp"), ("TMPDIR", "/scratch")), scratch_execution=True)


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
        ("typescript", (".ts", ".tsx"), TYPESCRIPT_PROFILE_ID, ("typecheck", "compilation", "typescript_test")),
        ("java", (".java",), JAVA_PROFILE_ID, ("compilation", "java_test")),
        ("kotlin", (".kt",), KOTLIN_PROFILE_ID, ("compilation", "kotlin_test")),
        ("go", (".go",), GO_PROFILE_ID, ("compilation", "go_test")),
        ("rust", (".rs",), RUST_PROFILE_ID, ("compilation", "rust_test")),
        ("c", (".c",), C_PROFILE_ID, ("compilation", "c_test")),
        ("cpp", (".cc", ".cpp", ".cxx"), CPP_PROFILE_ID, ("compilation", "cpp_test")),
    )
    for language, suffixes, profile_id, phases in definitions:
        files = tuple(path for path in changed if path.endswith(suffixes))
        if files:
            if language == "c":
                files += tuple(path for path in changed if path.endswith(".h"))
            elif language == "cpp":
                files += tuple(path for path in changed if path.endswith((".h", ".hh", ".hpp", ".hxx")))
            files = tuple(dict.fromkeys(files))
            config_names = {
                "typescript": {"tsconfig.json"}, "go": {"go.mod", "go.work"},
                "rust": {"Cargo.toml", "Cargo.lock"},
                "java": {"pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts"},
                "kotlin": {"AndroidManifest.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts"},
            }.get(language, set())
            configs = tuple(sorted(path for path in artifacts if PurePosixPath(path).name in config_names))
            reason = f"Detected from {len(files)} verified staged {language} file(s)."
            if language == "javascript":
                reason += " Module mode is resolved from .mjs/.cjs or the nearest staged package.json for .js."
            detections.append(LanguageDetection(
                language=language, files=files, config_files=configs, profile_id=profile_id,
                reason=reason,
                supported=True, eligible_phases=phases,
            ))
    unsupported: dict[str, list[str]] = {}
    scripts = [path for path in changed if path.endswith(".kts")]
    if scripts:
        unsupported["kotlin-script"] = scripts
    native_sources = any(path.endswith((".c", ".cc", ".cpp", ".cxx")) for path in changed)
    headers = [path for path in changed if path.endswith((".h", ".hh", ".hpp", ".hxx"))]
    if headers and not native_sources:
        unsupported["c/c++ header"] = headers
    for language, files in unsupported.items():
        detections.append(LanguageDetection(
            language=language, files=tuple(files), config_files=(), profile_id=None,
            reason=("Kotlin scripts are not executed by the Kotlin/JVM compiler profile."
                    if language == "kotlin-script" else
                    "Header-only changes are ambiguous without a verified C or C++ translation unit."),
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
                      or PurePosixPath(path).name.endswith("_test.py"))
        if len(tests) > 12:
            raise ExecutionPlanError("Python test selection exceeds the 12-file bound.", reason_code="budget_exceeded")
        if tests:
            steps.append(ExecutionStep("pytest", ("python", "-m", "pytest", "-q", "-p", "no:cacheprovider", *tests), tests))
    return _plan(profile, source_revision, workspace, steps)


def build_javascript_execution_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *,
                                    source_revision: str = "", workspace: str = "") -> ExecutionPlan:
    if profile.profile_id != JAVASCRIPT_PROFILE_ID or profile.language != "javascript":
        raise RuntimeProfileConfigurationError("The JavaScript planner requires the approved JavaScript profile.")
    paths = sorted(path for path in artifacts if path.endswith(profile.supported_suffixes))
    if len(paths) > 12:
        raise ExecutionPlanError("JavaScript source selection exceeds the 12-file bound.", reason_code="budget_exceeded")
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
_UNSAFE_TSC_EMIT_OPTIONS = {
    "allowImportingTsExtensions", "declaration", "declarationMap", "emitDeclarationOnly", "jsx",
    "module", "moduleResolution", "noEmit", "outFile", "sourceMap",
}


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
    steps = [ExecutionStep(
        "typecheck", ("tsc", "--noEmit", "--pretty", "false", "--incremental", "false", "--project", "tsconfig.json"), selected,
    )]
    tests = tuple(path for path in selected if _is_test_path(path, (".ts",)))
    if tests:
        if len(tests) > 4:
            raise ExecutionPlanError("TypeScript test selection exceeds the 4-file bound.",
                                     reason_code="budget_exceeded")
        if any(path.endswith(".tsx") for path in selected):
            raise ExecutionPlanError("TSX emission is outside the bounded TypeScript test profile.",
                                     reason_code="unsupported_project")
        _validate_typescript_test_subset(artifacts, selected)
        steps.append(ExecutionStep(
            "compilation",
            ("tsc", "--pretty", "false", "--incremental", "false", "--project", "tsconfig.json",
             "--noEmit", "false", "--noEmitOnError", "true", "--module", "commonjs",
             "--moduleResolution", "node", "--target", "ES2022", "--outDir", "/scratch/typescript",
             "--rootDir", ".", "--sourceMap", "false", "--declaration", "false"),
            selected,
        ))
        steps.extend(ExecutionStep(
            "typescript_test", ("node", f"/scratch/typescript/{PurePosixPath(path).with_suffix('.js')}"), (path,),
        ) for path in tests)
    return _plan(profile, source_revision, workspace, steps)


def _is_test_path(path: str, suffixes: tuple[str, ...]) -> bool:
    name = PurePosixPath(path).name.casefold()
    return path.endswith(suffixes) and (
        name.startswith("test_") or any(name.endswith(pattern) for pattern in (
            ".test.ts", ".spec.ts", "_test.ts", ".test.java", "test.java", "test.kt",
            "_test.kt", "_test.rs", ".test.c", "_test.c", ".test.cc", ".test.cpp",
            ".test.cxx", "_test.cc", "_test.cpp", "_test.cxx",
        ))
    )


_TS_IMPORT_PATTERN = re.compile(
    r"(?:\b(?:import|export)\s+(?:[^'\"]*?\s+from\s+)?|\brequire\s*\(|\bimport\s*\()"
    r"['\"]([^'\"]+)['\"]"
)


def _validate_typescript_test_subset(artifacts: Mapping[str, str], selected: tuple[str, ...]) -> None:
    raw = artifacts["tsconfig.json"]
    config = json.loads(raw)
    options = config.get("compilerOptions") or {}
    unsafe = _UNSAFE_TSC_EMIT_OPTIONS.intersection(options)
    if unsafe:
        raise ExecutionPlanError(
            f"TypeScript test emission does not allow compiler option: {sorted(unsafe)[0]}.",
            reason_code="unsupported_project",
        )
    selected_set = set(selected)
    for path in selected:
        for specifier in _TS_IMPORT_PATTERN.findall(artifacts[path]):
            if not specifier.startswith("./") and not specifier.startswith("../"):
                raise ExecutionPlanError(
                    f"TypeScript test execution supports verified relative imports only; found '{specifier}'.",
                    reason_code="dependency_unavailable",
                )
            candidate = PurePosixPath(path).parent / specifier
            if candidate.is_absolute() or ".." in candidate.parts:
                raise ExecutionPlanError(
                    f"TypeScript import '{specifier}' escapes the bounded workspace.",
                    reason_code="unsupported_project",
                )
            candidates = {
                str(candidate), str(candidate.with_suffix(".ts")), str(candidate.with_suffix(".tsx")),
                str(candidate / "index.ts"), str(candidate / "index.tsx"),
            }
            if not candidates.intersection(selected_set):
                raise ExecutionPlanError(
                    f"TypeScript import '{specifier}' is not an approved staged source.",
                    reason_code="dependency_unavailable",
                )


def _bounded_paths(artifacts: Mapping[str, str], suffixes: tuple[str, ...], *, language: str,
                   maximum: int = 12) -> tuple[str, ...]:
    paths = tuple(sorted(path for path in artifacts if path.endswith(suffixes)))
    if len(paths) > maximum:
        raise ExecutionPlanError(
            f"{language} source selection exceeds the {maximum}-file bound.", reason_code="budget_exceeded"
        )
    return paths


def _reject_build_files(artifacts: Mapping[str, str], names: set[str], message: str) -> None:
    matched = sorted(path for path in artifacts if PurePosixPath(path).name in names)
    if matched:
        raise ExecutionPlanError(f"{message} Found: {', '.join(matched[:3])}.", reason_code="unsupported_project")


def build_java_execution_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *,
                              source_revision: str = "", workspace: str = "") -> ExecutionPlan:
    if profile.profile_id != JAVA_PROFILE_ID or profile.language != "java":
        raise RuntimeProfileConfigurationError("The Java planner requires the approved Java profile.")
    _reject_build_files(artifacts, {"pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts"},
                        "Maven and Gradle projects are outside the compiler-only Java profile.")
    paths = _bounded_paths(artifacts, (".java",), language="Java")
    tests = tuple(path for path in paths if _is_test_path(path, (".java",)))
    if len(tests) > 4:
        raise ExecutionPlanError("Java test selection exceeds the 4-file bound.", reason_code="budget_exceeded")
    test_classes: list[str] = []
    for path in tests:
        content = artifacts[path]
        if not re.search(r"\bpublic\s+static\s+void\s+main\s*\(\s*String(?:\s*\[\s*\]|\.\.\.)", content):
            raise ExecutionPlanError(
                f"Java test entry point '{path}' must define public static void main(String[] args).",
                reason_code="unsupported_project",
            )
        package_match = re.search(r"(?m)^\s*package\s+([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*)\s*;", content)
        class_name = PurePosixPath(path).stem
        if not re.search(rf"\bclass\s+{re.escape(class_name)}\b", content):
            raise ExecutionPlanError(
                f"Java test file '{path}' must declare a class matching its filename.",
                reason_code="unsupported_project",
            )
        test_classes.append(f"{package_match.group(1)}.{class_name}" if package_match else class_name)
    steps = [] if not paths else [ExecutionStep(
        "compilation", ("javac", "-proc:none", "-implicit:none", "-classpath", "", "-sourcepath", "",
                        "-d", "/scratch", *paths), paths,
    )]
    steps.extend(ExecutionStep("java_test", ("java", "-cp", "/scratch", class_name), (path,))
                 for path, class_name in zip(tests, test_classes, strict=True))
    return _plan(profile, source_revision, workspace, steps)


def _is_android_workspace(artifacts: Mapping[str, str]) -> bool:
    if any(PurePosixPath(path).name == "AndroidManifest.xml" for path in artifacts):
        return True
    markers = ("com.android.application", "com.android.library", "android {")
    return any(PurePosixPath(path).name in {"build.gradle", "build.gradle.kts"}
               and any(marker in content for marker in markers) for path, content in artifacts.items())


def build_kotlin_execution_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *,
                                source_revision: str = "", workspace: str = "") -> ExecutionPlan:
    if profile.profile_id != KOTLIN_PROFILE_ID or profile.language != "kotlin":
        raise RuntimeProfileConfigurationError("The Kotlin planner requires the approved Kotlin/JVM profile.")
    if _is_android_workspace(artifacts):
        raise ExecutionPlanError("Android projects require a separately approved Android SDK/Gradle runner.",
                                 reason_code="unsupported_project")
    _reject_build_files(artifacts, {"pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle", "settings.gradle.kts"},
                        "Gradle and Maven projects are outside the plain Kotlin/JVM profile.")
    paths = _bounded_paths(artifacts, (".kt",), language="Kotlin/JVM")
    tests = tuple(path for path in paths if _is_test_path(path, (".kt",)))
    if len(tests) > 4:
        raise ExecutionPlanError("Kotlin test selection exceeds the 4-file bound.", reason_code="budget_exceeded")
    test_classes: list[str] = []
    for path in tests:
        content = artifacts[path]
        if not re.search(r"(?m)^\s*fun\s+main\s*\(", content):
            raise ExecutionPlanError(
                f"Kotlin test entry point '{path}' must define a top-level fun main(...).",
                reason_code="unsupported_project",
            )
        package_match = re.search(r"(?m)^\s*package\s+([A-Za-z_][\w]*(?:\.[A-Za-z_][\w]*)*)\s*$", content)
        stem = PurePosixPath(path).stem
        generated = f"{stem[:1].upper()}{stem[1:]}Kt"
        test_classes.append(f"{package_match.group(1)}.{generated}" if package_match else generated)
    steps = [] if not paths else [ExecutionStep(
        "compilation", ("kotlinc", *paths, "-d", "/scratch/devpilot-kotlin.jar"), paths,
    )]
    steps.extend(ExecutionStep(
        "kotlin_test", ("kotlin", "-classpath", "/scratch/devpilot-kotlin.jar", class_name), (path,),
    ) for path, class_name in zip(tests, test_classes, strict=True))
    return _plan(profile, source_revision, workspace, steps)


def _validate_go_mod(artifacts: Mapping[str, str]) -> tuple[str, ...]:
    manifests = tuple(sorted(path for path in artifacts if PurePosixPath(path).name in {"go.mod", "go.work"}))
    if any(PurePosixPath(path).name == "go.work" for path in manifests) or len(
        [path for path in manifests if PurePosixPath(path).name == "go.mod"]
    ) > 1:
        raise ExecutionPlanError("Go workspaces and multi-module proposals are unsupported.",
                                 reason_code="unsupported_project")
    for path in manifests:
        directives = []
        in_require_block = False
        for raw_line in artifacts[path].splitlines():
            line = raw_line.split("//", 1)[0].strip()
            if not line:
                continue
            if in_require_block:
                if line == ")":
                    in_require_block = False
                    continue
                directives.append("require")
                continue
            name = line.split(maxsplit=1)[0]
            if name == "require" and line.endswith("("):
                in_require_block = True
            directives.append(name)
        unsupported = sorted(set(directives) - {"module", "go"})
        if unsupported or in_require_block:
            raise ExecutionPlanError(
                "Go module dependencies and advanced directives are unavailable in the offline profile.",
                reason_code="dependency_unavailable",
            )
    return manifests


def build_go_execution_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *,
                            source_revision: str = "", workspace: str = "") -> ExecutionPlan:
    if profile.profile_id != GO_PROFILE_ID or profile.language != "go":
        raise RuntimeProfileConfigurationError("The Go planner requires the approved Go profile.")
    paths = _bounded_paths(artifacts, (".go",), language="Go")
    if not paths:
        return _plan(profile, source_revision, workspace, [])
    parents = {str(PurePosixPath(path).parent) for path in paths}
    if len(parents) != 1:
        raise ExecutionPlanError("The initial Go profile supports one bounded package directory only.",
                                 reason_code="unsupported_project")
    _validate_go_mod(artifacts)
    steps = [ExecutionStep(
        "compilation", ("go", "test", "-c", "-o", "/scratch/devpilot-go.test", *paths), paths,
    )]
    tests = tuple(path for path in paths if path.endswith("_test.go") and re.search(
        r"(?m)^\s*func\s+Test[A-Za-z0-9_]*\s*\(\s*\w+\s+\*testing\.T\s*\)", artifacts[path]
    ))
    if tests:
        steps.append(ExecutionStep(
            "go_test", ("go", "test", "-json", "-count=1", "-timeout=20s", *paths), tests,
        ))
    return _plan(profile, source_revision, workspace, steps)


_RUST_EXTERNAL_PATTERN = re.compile(r"(?m)^\s*(?:extern\s+crate\b|mod\s+[A-Za-z_][A-Za-z0-9_]*\s*;)|(?:include|include_str|include_bytes)!\s*\(|#\s*\[\s*path\s*=")


def build_rust_execution_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *,
                              source_revision: str = "", workspace: str = "") -> ExecutionPlan:
    if profile.profile_id != RUST_PROFILE_ID or profile.language != "rust":
        raise RuntimeProfileConfigurationError("The Rust planner requires the approved Rust profile.")
    _reject_build_files(artifacts, {"Cargo.toml", "Cargo.lock"},
                        "Cargo manifests/build hooks are outside the compiler-only Rust profile.")
    paths = _bounded_paths(artifacts, (".rs",), language="Rust", maximum=1)
    if paths and _RUST_EXTERNAL_PATTERN.search(artifacts[paths[0]]):
        raise ExecutionPlanError("Rust external modules, crates and include macros are unsupported.",
                                 reason_code="unsupported_project")
    has_tests = bool(paths and re.search(r"(?m)^\s*#\s*\[\s*test\s*]\s*$", artifacts[paths[0]]))
    if has_tests:
        steps = [ExecutionStep(
            "compilation", ("rustc", "--edition=2021", "--test", "-o", "/scratch/devpilot-rust-test", paths[0]), paths,
        ), ExecutionStep(
            "rust_test", ("/scratch/devpilot-rust-test", "--test-threads=1"), paths,
        )]
    else:
        steps = [] if not paths else [ExecutionStep(
            "compilation", ("rustc", "--edition=2021", "--crate-type=lib", "--emit=metadata",
                            "-o", "/scratch/devpilot-rust.rmeta", paths[0]), paths,
        )]
    return _plan(profile, source_revision, workspace, steps)


_C_STANDARD_HEADERS = {
    "assert.h", "complex.h", "ctype.h", "errno.h", "fenv.h", "float.h", "inttypes.h", "limits.h",
    "locale.h", "math.h", "setjmp.h", "signal.h", "stdalign.h", "stdarg.h", "stdatomic.h", "stdbool.h",
    "stddef.h", "stdint.h", "stdio.h", "stdlib.h", "string.h", "threads.h", "time.h", "uchar.h", "wchar.h",
    "wctype.h",
}
_CPP_STANDARD_HEADERS = _C_STANDARD_HEADERS | {
    "algorithm", "array", "atomic", "bit", "cassert", "cctype", "cerrno", "chrono", "cmath", "concepts",
    "cstddef", "cstdint", "cstdio", "cstdlib", "cstring", "exception", "filesystem", "functional", "future",
    "initializer_list", "iostream", "iterator", "limits", "map", "memory", "mutex", "new", "numeric",
    "optional", "queue", "random", "ranges", "set", "span", "sstream", "stdexcept", "string", "string_view",
    "thread", "tuple", "type_traits", "unordered_map", "unordered_set", "utility", "variant", "vector",
}
_INCLUDE_PATTERN = re.compile(r"(?m)^\s*#\s*include\s*([<\"])([^>\"]+)[>\"]")


def _validate_native_includes(artifacts: Mapping[str, str], paths: tuple[str, ...], *, cpp: bool) -> None:
    standard = _CPP_STANDARD_HEADERS if cpp else _C_STANDARD_HEADERS
    for source_path in paths:
        source = artifacts[source_path]
        directives = re.findall(r"(?m)^\s*#\s*include\b[^\r\n]*", source)
        includes = _INCLUDE_PATTERN.findall(source)
        if len(directives) != len(includes):
            raise ExecutionPlanError(f"Macro or malformed includes are unsupported in {source_path}.",
                                     reason_code="unsupported_project")
        for delimiter, value in includes:
            include = PurePosixPath(value.replace("\\", "/"))
            if include.is_absolute() or ".." in include.parts:
                raise ExecutionPlanError(f"Unsafe native include '{value}' in {source_path}.",
                                         reason_code="unsupported_project")
            if delimiter == "<":
                if value not in standard:
                    raise ExecutionPlanError(f"External system header '{value}' is not approved.",
                                             reason_code="dependency_unavailable")
                continue
            relative = str(PurePosixPath(source_path).parent / include)
            if relative.startswith("./"):
                relative = relative[2:]
            if relative not in artifacts and str(include) not in artifacts:
                raise ExecutionPlanError(f"Approved local header '{value}' is missing from the bounded workspace.",
                                         reason_code="dependency_unavailable")


def _build_native_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *, compiler: str,
                       standard: str, cpp: bool, source_revision: str, workspace: str) -> ExecutionPlan:
    sources = _bounded_paths(artifacts, profile.supported_suffixes, language="C++" if cpp else "C", maximum=4)
    header_suffixes = (".h", ".hh", ".hpp", ".hxx") if cpp else (".h",)
    headers = _bounded_paths(artifacts, header_suffixes, language="C++ headers" if cpp else "C headers", maximum=12)
    _validate_native_includes(artifacts, sources + headers, cpp=cpp)
    tests = tuple(path for path in sources if _is_test_path(path, profile.supported_suffixes))
    if len(tests) > 1:
        raise ExecutionPlanError(
            f"The initial {profile.language} test profile supports exactly one test entry point.",
            reason_code="unsupported_project",
        )
    if tests:
        test_path = tests[0]
        if not re.search(r"\b(?:int|auto)\s+main\s*\(", artifacts[test_path]):
            raise ExecutionPlanError(
                f"Native test entry point '{test_path}' must define main().",
                reason_code="unsupported_project",
            )
        if any(re.search(r"\b(?:int|auto)\s+main\s*\(", artifacts[path])
               for path in sources if path != test_path):
            raise ExecutionPlanError(
                "Production sources with a second main() are outside the bounded native test contract.",
                reason_code="unsupported_project",
            )
        binary = f"/scratch/devpilot-{profile.language}-test"
        steps = [ExecutionStep(
            "compilation", (compiler, f"-std={standard}", "-Wall", "-Wextra", "-Wpedantic",
                            *sources, "-o", binary), (*sources, *headers),
        ), ExecutionStep(f"{profile.language}_test", (binary,), (test_path,))]
    else:
        steps = [ExecutionStep(
            "compilation", (compiler, f"-std={standard}", "-Wall", "-Wextra", "-Wpedantic", "-c", source,
                            "-o", f"/scratch/devpilot-{profile.language}-{index}.o"), (source, *headers),
        ) for index, source in enumerate(sources)]
    return _plan(profile, source_revision, workspace, steps)


def build_c_execution_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *,
                           source_revision: str = "", workspace: str = "") -> ExecutionPlan:
    if profile.profile_id != C_PROFILE_ID or profile.language != "c":
        raise RuntimeProfileConfigurationError("The C planner requires the approved C profile.")
    _reject_build_files(artifacts, {"Makefile", "makefile", "CMakeLists.txt"},
                        "Make and CMake projects are outside the compiler-only C profile.")
    return _build_native_plan(profile, artifacts, compiler="gcc", standard="c17", cpp=False,
                              source_revision=source_revision, workspace=workspace)


def build_cpp_execution_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *,
                             source_revision: str = "", workspace: str = "") -> ExecutionPlan:
    if profile.profile_id != CPP_PROFILE_ID or profile.language != "cpp":
        raise RuntimeProfileConfigurationError("The C++ planner requires the approved C++ profile.")
    _reject_build_files(artifacts, {"Makefile", "makefile", "CMakeLists.txt"},
                        "Make and CMake projects are outside the compiler-only C++ profile.")
    return _build_native_plan(profile, artifacts, compiler="g++", standard="c++20", cpp=True,
                              source_revision=source_revision, workspace=workspace)


def build_execution_plan(profile: RuntimeProfile, artifacts: Mapping[str, str], *,
                         source_revision: str = "", workspace: str = "") -> ExecutionPlan:
    return {"python": build_python_execution_plan, "javascript": build_javascript_execution_plan,
            "typescript": build_typescript_execution_plan, "java": build_java_execution_plan,
            "kotlin": build_kotlin_execution_plan, "go": build_go_execution_plan,
            "rust": build_rust_execution_plan, "c": build_c_execution_plan,
            "cpp": build_cpp_execution_plan}[profile.language](
        profile, artifacts, source_revision=source_revision, workspace=workspace)
