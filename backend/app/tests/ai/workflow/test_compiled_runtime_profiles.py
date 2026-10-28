from dataclasses import replace

import pytest

from ai.agents.post_change_schemas import TestCommandResult as CommandResult
from ai.agents.testing_agent import TestingAgent, TestingWorkspace
from ai.execution import (
    DockerExecutionError,
    DockerTestRunner,
    ExecutionPlanError,
    ExecutionStep,
    build_c_execution_plan,
    build_cpp_execution_plan,
    build_execution_plan,
    build_go_execution_plan,
    build_java_execution_plan,
    build_kotlin_execution_plan,
    build_rust_execution_plan,
    c_runtime_profile,
    cpp_runtime_profile,
    detect_languages,
    go_runtime_profile,
    java_runtime_profile,
    javascript_runtime_profile,
    kotlin_runtime_profile,
    python_runtime_profile,
    rust_runtime_profile,
    workspace_digest,
)
from ai.execution.docker_runner import _go_test_counts


SOURCE = "a" * 40
DIGESTS = {language: "sha256:" + character * 64 for language, character in zip(
    ("java", "kotlin", "go", "rust", "c", "cpp"), "def123", strict=True
)}


@pytest.mark.parametrize("factory", [
    java_runtime_profile, kotlin_runtime_profile, go_runtime_profile,
    rust_runtime_profile, c_runtime_profile, cpp_runtime_profile,
])
@pytest.mark.parametrize("value", [None, "", "runner:latest", "sha256:short"])
def test_compiled_profiles_reject_missing_or_mutable_images(factory, value):
    with pytest.raises(ValueError, match="sha256"):
        factory(value)


def test_detection_order_and_evidence_cover_all_nine_profiles():
    artifacts = {
        "a.py": "", "b.js": "", "c.ts": "", "D.java": "", "E.kt": "", "f.go": "",
        "g.rs": "", "h.c": "", "h.h": "", "i.cpp": "", "i.hpp": "",
    }
    detections = detect_languages(artifacts, list(reversed(artifacts)))
    assert [item.language for item in detections] == [
        "python", "javascript", "typescript", "java", "kotlin", "go", "rust", "c", "cpp"
    ]
    assert detections[7].files == ("h.c", "h.h")
    assert detections[8].files == ("i.cpp", "h.h", "i.hpp")


def test_header_only_and_kotlin_script_changes_remain_visible_but_unsupported():
    artifacts = {"api.h": "#pragma once", "tool.kts": "println(1)"}
    detections = detect_languages(artifacts, list(artifacts))
    assert [(item.language, item.supported) for item in detections] == [
        ("kotlin-script", False), ("c/c++ header", False)
    ]


def test_java_plan_is_exact_and_rejects_build_tools_or_mixed_kotlin():
    profile = java_runtime_profile(DIGESTS["java"])
    artifacts = {"src/Example.java": "final class Example {}"}
    plan = build_java_execution_plan(profile, artifacts)
    assert plan.steps[0].argv == (
        "javac", "-proc:none", "-implicit:none", "-classpath", "", "-sourcepath", "",
        "-d", "/scratch", "src/Example.java",
    )
    with pytest.raises(ExecutionPlanError) as build_error:
        build_java_execution_plan(profile, {**artifacts, "pom.xml": "<project/>"})
    assert build_error.value.reason_code == "unsupported_project"
    with pytest.raises(ExecutionPlanError, match="joint classpath"):
        build_java_execution_plan(profile, {**artifacts, "Other.kt": "class Other"})


def test_kotlin_jvm_plan_is_exact_and_android_or_gradle_fails_closed():
    profile = kotlin_runtime_profile(DIGESTS["kotlin"])
    plan = build_kotlin_execution_plan(profile, {"src/Value.kt": "data class Value(val n: Int)"})
    assert plan.steps[0].argv == (
        "kotlinc", "src/Value.kt", "-d", "/scratch/devpilot-kotlin.jar",
    )
    with pytest.raises(ExecutionPlanError) as android_error:
        build_kotlin_execution_plan(profile, {
            "src/Value.kt": "class Value", "AndroidManifest.xml": "<manifest />",
        })
    assert android_error.value.reason_code == "unsupported_project"
    with pytest.raises(ExecutionPlanError, match="Gradle"):
        build_kotlin_execution_plan(profile, {"Value.kt": "class Value", "build.gradle.kts": "plugins {}"})


def test_go_plan_is_one_offline_package_with_separate_compile_and_test_phases():
    profile = go_runtime_profile(DIGESTS["go"])
    artifacts = {
        "calc.go": "package calc\nfunc Add(a,b int) int { return a+b }\n",
        "calc_test.go": "package calc\nimport \"testing\"\nfunc TestAdd(t *testing.T) {}\n",
        "go.mod": "module example.test/calc\ngo 1.24\n",
    }
    plan = build_go_execution_plan(profile, artifacts)
    assert [step.phase for step in plan.steps] == ["compilation", "go_test"]
    assert plan.steps[0].argv[:5] == ("go", "test", "-c", "-o", "/scratch/devpilot-go.test")
    assert plan.steps[1].argv[:5] == ("go", "test", "-json", "-count=1", "-timeout=20s")
    assert ("GOPROXY", "off") in profile.environment
    assert ("GOENV", "off") in profile.environment
    assert ("GOWORK", "off") in profile.environment
    assert ("GOTOOLCHAIN", "local") in profile.environment
    assert profile.scratch_execution is True


@pytest.mark.parametrize("artifacts, reason", [
    ({"a/a.go": "package a", "b/b.go": "package b"}, "unsupported_project"),
    ({"a.go": "package a", "go.mod": "module a\ngo 1.24\nrequire example.com/x v1.0.0\n"}, "dependency_unavailable"),
    ({"a.go": "package a", "go.work": "go 1.24\nuse ./a\n"}, "unsupported_project"),
])
def test_go_rejects_multi_package_or_dependency_resolving_projects(artifacts, reason):
    with pytest.raises(ExecutionPlanError) as error:
        build_go_execution_plan(go_runtime_profile(DIGESTS["go"]), artifacts)
    assert error.value.reason_code == reason


def test_go_json_counts_are_measured_per_test_only():
    output = "\n".join([
        '{"Action":"run","Test":"TestA"}', '{"Action":"pass","Test":"TestA"}',
        '{"Action":"skip","Test":"TestB"}', '{"Action":"pass","Package":"example"}',
    ])
    assert _go_test_counts(output) == (1, 0, 1)
    assert _go_test_counts("not json") == (None, None, None)


def test_rust_is_single_file_compiler_only_and_rejects_cargo_or_external_reads():
    profile = rust_runtime_profile(DIGESTS["rust"])
    plan = build_rust_execution_plan(profile, {"lib.rs": "pub fn value() -> i32 { 1 }"})
    assert plan.steps[0].argv == (
        "rustc", "--edition=2021", "--crate-type=lib", "--emit=metadata",
        "-o", "/scratch/devpilot-rust.rmeta", "lib.rs",
    )
    with pytest.raises(ExecutionPlanError) as cargo_error:
        build_rust_execution_plan(profile, {"lib.rs": "pub fn x() {}", "Cargo.toml": "[package]"})
    assert cargo_error.value.reason_code == "unsupported_project"
    with pytest.raises(ExecutionPlanError, match="include macros"):
        build_rust_execution_plan(profile, {"lib.rs": 'const X: &str = include_str!("../secret");'})


def test_c_plan_uses_fixed_flags_and_validates_local_and_system_headers():
    profile = c_runtime_profile(DIGESTS["c"])
    artifacts = {"src/value.c": '#include "value.h"\n#include <stdint.h>\nint value(void){return 1;}\n',
                 "src/value.h": "int value(void);\n"}
    plan = build_c_execution_plan(profile, artifacts)
    assert plan.steps[0].argv == (
        "gcc", "-std=c17", "-Wall", "-Wextra", "-Wpedantic", "-c", "src/value.c",
        "-o", "/scratch/devpilot-c-0.o",
    )
    with pytest.raises(ExecutionPlanError) as external:
        build_c_execution_plan(profile, {"value.c": "#include <curl/curl.h>\n"})
    assert external.value.reason_code == "dependency_unavailable"
    with pytest.raises(ExecutionPlanError, match="Unsafe native include"):
        build_c_execution_plan(profile, {"value.c": '#include "../secret.h"\n'})
    with pytest.raises(ExecutionPlanError, match="Macro or malformed"):
        build_c_execution_plan(profile, {"value.c": '#define HEADER "/etc/passwd"\n#include HEADER\n'})


def test_cpp_plan_is_separate_cxx20_contract_and_rejects_build_scripts():
    profile = cpp_runtime_profile(DIGESTS["cpp"])
    plan = build_cpp_execution_plan(profile, {"value.cpp": "#include <vector>\nint value(){return 1;}\n"})
    assert plan.steps[0].argv == (
        "g++", "-std=c++20", "-Wall", "-Wextra", "-Wpedantic", "-c", "value.cpp",
        "-o", "/scratch/devpilot-cpp-0.o",
    )
    with pytest.raises(ExecutionPlanError) as cmake:
        build_cpp_execution_plan(profile, {"value.cpp": "int x;", "CMakeLists.txt": "project(x)"})
    assert cmake.value.reason_code == "unsupported_project"


@pytest.mark.parametrize("profile, artifacts", [
    (java_runtime_profile(DIGESTS["java"]), {"A.java": "class A {}"}),
    (kotlin_runtime_profile(DIGESTS["kotlin"]), {"A.kt": "class A"}),
    (go_runtime_profile(DIGESTS["go"]), {"a.go": "package a"}),
    (rust_runtime_profile(DIGESTS["rust"]), {"a.rs": "pub fn a() {}"}),
    (c_runtime_profile(DIGESTS["c"]), {"a.c": "int a(void){return 1;}"}),
    (cpp_runtime_profile(DIGESTS["cpp"]), {"a.cpp": "int a(){return 1;}"}),
])
def test_runner_rejects_forged_compiled_language_commands(profile, artifacts):
    digest = workspace_digest(SOURCE, artifacts)
    plan = build_execution_plan(profile, artifacts, source_revision=SOURCE, workspace=digest)
    forged = replace(plan, steps=(ExecutionStep("compilation", ("sh", "-c", "evil")),))
    with pytest.raises(DockerExecutionError, match="server-owned runtime profile"):
        DockerTestRunner(profile)._validate_plan(
            forged, artifacts, source_revision=SOURCE, expected_workspace_digest=digest,
        )


class FakeRunner:
    def __init__(self, profile):
        self.profile = profile
        self.calls = 0

    def run(self, artifacts, plan, **kwargs):
        self.calls += 1
        return [CommandResult(
            command=" ".join(step.argv), argv=list(step.argv), phase=step.phase,
            language=self.profile.language, selected_files=list(step.selected_files), status="passed",
            exit_code=0, duration_ms=1, output="ok", cleanup_attempted=True, cleanup_succeeded=True,
            passed_count=1 if step.phase == "go_test" else None,
        ) for step in plan.steps]


def test_compiler_only_languages_remain_not_run_but_go_tests_can_pass():
    java_files = {"A.java": "class A {}"}
    java_workspace = TestingWorkspace(java_files, list(java_files), SOURCE, "x" * 64)
    java_result = TestingAgent().execute([], {"java": FakeRunner(java_runtime_profile(DIGESTS["java"]))}, java_workspace)
    assert java_result.status == "not_run"
    assert java_result.language_results[0].compile_status == "passed"
    assert java_result.language_results[0].test_status == "not_run"
    assert java_result.language_results[0].toolchain == "OpenJDK javac 21.0.6"

    go_files = {"a.go": "package a", "a_test.go": "package a"}
    go_workspace = TestingWorkspace(go_files, list(go_files), SOURCE, "y" * 64)
    go_result = TestingAgent().execute([], {"go": FakeRunner(go_runtime_profile(DIGESTS["go"]))}, go_workspace)
    assert go_result.status == "passed"
    assert go_result.regression_status == "passed"


def test_unsupported_android_project_is_truthful_and_never_invokes_runner():
    files = {"Main.kt": "class Main", "AndroidManifest.xml": "<manifest />"}
    runner = FakeRunner(kotlin_runtime_profile(DIGESTS["kotlin"]))
    result = TestingAgent().execute([], {"kotlin": runner}, TestingWorkspace(files, ["Main.kt"], SOURCE, "a" * 64))
    assert result.status == "not_run"
    assert result.language_results[0].reason_code == "unsupported_project"
    assert runner.calls == 0


def test_overall_command_budget_rejects_every_planned_profile_before_execution():
    files = {f"web/f{index}.js": "module.exports = 1" for index in range(12)}
    files.update({f"native/f{index}.c": "int value(void){return 1;}" for index in range(4)})
    files["app.py"] = "value = 1\n"
    runners = {
        "python": FakeRunner(python_runtime_profile("sha256:" + "a" * 64)),
        "javascript": FakeRunner(javascript_runtime_profile("sha256:" + "b" * 64)),
        "c": FakeRunner(c_runtime_profile(DIGESTS["c"])),
    }
    workspace = TestingWorkspace(files, list(files), SOURCE, "z" * 64)
    result = TestingAgent().execute([], runners, workspace)
    assert result.status == "not_run"
    assert all(item.reason_code == "budget_exceeded" for item in result.language_results)
    assert all(runner.calls == 0 for runner in runners.values())


def test_cleanup_failure_is_a_failed_language_result():
    files = {"A.java": "class A {}"}
    runner = FakeRunner(java_runtime_profile(DIGESTS["java"]))

    original = FakeRunner.run.__get__(runner, FakeRunner)
    runner.run = lambda *args, **kwargs: [item.model_copy(update={"cleanup_succeeded": False})
                                         for item in original(*args, **kwargs)]
    result = TestingAgent().execute([], {"java": runner}, TestingWorkspace(files, list(files), SOURCE, "q" * 64))
    assert result.status == "failed"
    assert result.language_results[0].reason_code == "runtime_error"
