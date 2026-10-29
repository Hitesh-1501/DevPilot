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
    typescript_runtime_profile,
    workspace_digest,
)
from ai.execution.docker_runner import _go_test_counts, _rust_summary_count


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


def test_java_plan_is_exact_and_rejects_build_tools():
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
    mixed_plan = build_java_execution_plan(profile, {**artifacts, "Other.kt": "class Other"})
    assert mixed_plan.steps[0].selected_files == ("src/Example.java",)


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


def test_java_and_kotlin_bounded_entry_point_tests_have_exact_commands():
    java = build_java_execution_plan(java_runtime_profile(DIGESTS["java"]), {
        "src/example/ValueTest.java": (
            "package example; public final class ValueTest { "
            "public static void main(String[] args) { if (1 + 1 != 2) throw new AssertionError(); } }"
        ),
    })
    assert [step.phase for step in java.steps] == ["compilation", "java_test"]
    assert java.steps[1].argv == ("java", "-cp", "/scratch", "example.ValueTest")

    kotlin = build_kotlin_execution_plan(kotlin_runtime_profile(DIGESTS["kotlin"]), {
        "src/example/valueTest.kt": "package example\nfun main() { check(1 + 1 == 2) }\n",
    })
    assert [step.phase for step in kotlin.steps] == ["compilation", "kotlin_test"]
    assert kotlin.steps[1].argv == (
        "kotlin", "-classpath", "/scratch/devpilot-kotlin.jar", "example.ValueTestKt",
    )


@pytest.mark.parametrize("builder,profile,artifacts,message", [
    (build_java_execution_plan, java_runtime_profile(DIGESTS["java"]),
     {"ValueTest.java": "class ValueTest {}"}, "public static void main"),
    (build_kotlin_execution_plan, kotlin_runtime_profile(DIGESTS["kotlin"]),
     {"ValueTest.kt": "class ValueTest"}, "top-level fun main"),
])
def test_jvm_test_named_files_without_approved_entry_points_fail_closed(builder, profile, artifacts, message):
    with pytest.raises(ExecutionPlanError, match=message):
        builder(profile, artifacts)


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
    assert ("GO111MODULE", "off") in profile.environment
    assert ("GOMAXPROCS", "2") in profile.environment
    assert ("GOFLAGS", "-p=1") in profile.environment
    assert profile.limits.timeout_seconds == 60
    assert profile.limits.tmpfs_size == "128m"
    assert profile.limits.cpus == "1.0"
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


def test_go_test_file_without_eligible_test_function_remains_compile_only():
    plan = build_go_execution_plan(go_runtime_profile(DIGESTS["go"]), {
        "value.go": "package value\nfunc Value() int { return 1 }\n",
        "value_test.go": "package value\nfunc helper() {}\n",
    })
    assert [step.phase for step in plan.steps] == ["compilation"]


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


def test_rust_test_harness_is_compiled_and_executed_with_measured_summary():
    profile = rust_runtime_profile(DIGESTS["rust"])
    plan = build_rust_execution_plan(profile, {
        "lib.rs": "#[test]\nfn adds() { assert_eq!(1 + 1, 2); }\n",
    })
    assert [step.phase for step in plan.steps] == ["compilation", "rust_test"]
    assert plan.steps[0].argv == (
        "rustc", "--edition=2021", "--test", "-o", "/scratch/devpilot-rust-test", "lib.rs",
    )
    assert plan.steps[1].argv == ("/scratch/devpilot-rust-test", "--test-threads=1")
    output = "test result: ok. 2 passed; 1 failed; 3 ignored; 0 measured; 0 filtered out"
    assert _rust_summary_count(output, "passed") == 2
    assert _rust_summary_count(output, "failed") == 1
    assert _rust_summary_count(output, "ignored") == 3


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


@pytest.mark.parametrize("builder,profile,artifacts,compile_argv,test_argv", [
    (build_c_execution_plan, c_runtime_profile(DIGESTS["c"]),
     {"value.c": "int value(void){return 1;}", "value_test.c": "int value(void); int main(void){return value()!=1;}"},
     ("gcc", "-std=c17", "-Wall", "-Wextra", "-Wpedantic", "value.c", "value_test.c",
      "-o", "/scratch/devpilot-c-test"),
     ("/scratch/devpilot-c-test",)),
    (build_cpp_execution_plan, cpp_runtime_profile(DIGESTS["cpp"]),
     {"value.cpp": "int value(){return 1;}", "value_test.cpp": "int value(); int main(){return value()!=1;}"},
     ("g++", "-std=c++20", "-Wall", "-Wextra", "-Wpedantic", "value.cpp", "value_test.cpp",
      "-o", "/scratch/devpilot-cpp-test"),
     ("/scratch/devpilot-cpp-test",)),
])
def test_native_test_entry_points_are_linked_and_executed_exactly(
    builder, profile, artifacts, compile_argv, test_argv,
):
    plan = builder(profile, artifacts)
    assert [step.phase for step in plan.steps] == ["compilation", f"{profile.language}_test"]
    assert plan.steps[0].argv == compile_argv
    assert plan.steps[1].argv == test_argv
    assert profile.scratch_execution is True


def test_native_test_contract_rejects_multiple_entry_points():
    profile = c_runtime_profile(DIGESTS["c"])
    with pytest.raises(ExecutionPlanError, match="second main"):
        build_c_execution_plan(profile, {
            "app.c": "int main(void){return 0;}",
            "app_test.c": "int main(void){return 0;}",
        })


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

    go_files = {
        "a.go": "package a",
        "a_test.go": "package a\nimport \"testing\"\nfunc TestA(t *testing.T) {}",
    }
    go_workspace = TestingWorkspace(go_files, list(go_files), SOURCE, "y" * 64)
    go_result = TestingAgent().execute([], {"go": FakeRunner(go_runtime_profile(DIGESTS["go"]))}, go_workspace)
    assert go_result.status == "passed"
    assert go_result.regression_status == "passed"


@pytest.mark.parametrize("language,profile,files", [
    ("java", java_runtime_profile(DIGESTS["java"]), {
        "ValueTest.java": "public class ValueTest { public static void main(String[] args) {} }",
    }),
    ("kotlin", kotlin_runtime_profile(DIGESTS["kotlin"]), {
        "ValueTest.kt": "fun main() { check(true) }",
    }),
    ("rust", rust_runtime_profile(DIGESTS["rust"]), {
        "value.rs": "#[test]\nfn value() { assert_eq!(1, 1); }",
    }),
    ("c", c_runtime_profile(DIGESTS["c"]), {
        "value_test.c": "int main(void){return 0;}",
    }),
    ("cpp", cpp_runtime_profile(DIGESTS["cpp"]), {
        "value_test.cpp": "int main(){return 0;}",
    }),
])
def test_bounded_compiled_entry_point_tests_aggregate_as_executed(language, profile, files):
    result = TestingAgent().execute([], {language: FakeRunner(profile)}, TestingWorkspace(
        files, list(files), SOURCE, "v" * 64,
    ))
    assert result.status == "passed"
    assert result.regression_status == "passed"
    assert result.language_results[0].compile_status == "passed"
    assert result.language_results[0].test_status == "passed"


def test_unsupported_android_project_is_truthful_and_never_invokes_runner():
    files = {"Main.kt": "class Main", "AndroidManifest.xml": "<manifest />"}
    runner = FakeRunner(kotlin_runtime_profile(DIGESTS["kotlin"]))
    result = TestingAgent().execute([], {"kotlin": runner}, TestingWorkspace(files, ["Main.kt"], SOURCE, "a" * 64))
    assert result.status == "not_run"
    assert result.language_results[0].reason_code == "unsupported_project"
    assert runner.calls == 0


def test_overall_command_budget_rejects_every_planned_profile_before_execution():
    files = {f"web/f{index}.js": "module.exports = 1" for index in range(12)}
    files["web/f0.test.js"] = files.pop("web/f0.js")
    files.update({f"native/f{index}.c": "int value(void){return 1;}" for index in range(4)})
    files["test_app.py"] = "def test_value(): assert True\n"
    files.update({
        f"jvm/Value{index}Test.java": (
            f"public class Value{index}Test {{ public static void main(String[] args) {{}} }}"
        ) for index in range(4)
    })
    files["jvm/ValueTest.kt"] = "fun main() { check(true) }"
    runners = {
        "python": FakeRunner(python_runtime_profile("sha256:" + "a" * 64)),
        "javascript": FakeRunner(javascript_runtime_profile("sha256:" + "b" * 64)),
        "c": FakeRunner(c_runtime_profile(DIGESTS["c"])),
        "java": FakeRunner(java_runtime_profile(DIGESTS["java"])),
        "kotlin": FakeRunner(kotlin_runtime_profile(DIGESTS["kotlin"])),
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


def test_minimal_nine_language_test_plan_fits_bounded_aggregate_and_all_results_remain_independent():
    files = {
        "test_app.py": "def test_ok(): assert True\n",
        "web.test.cjs": "const test=require('node:test'); test('ok',()=>{});",
        "typed.test.ts": "if (1 + 1 !== 2) throw new Error('failed');",
        "tsconfig.json": '{"files":["typed.test.ts"]}',
        "ValueTest.java": "public class ValueTest { public static void main(String[] args) {} }",
        "KotlinTest.kt": "fun main() { check(true) }",
        "value.go": "package value\nfunc Value() int { return 1 }",
        "value_test.go": "package value\nimport \"testing\"\nfunc TestValue(t *testing.T) {}",
        "value.rs": "#[test]\nfn value() { assert_eq!(1, 1); }",
        "value_test.c": "int main(void){return 0;}",
        "value_test.cpp": "int main(){return 0;}",
    }
    runners = {
        "python": FakeRunner(python_runtime_profile("sha256:" + "a" * 64)),
        "javascript": FakeRunner(javascript_runtime_profile("sha256:" + "b" * 64)),
        "typescript": FakeRunner(typescript_runtime_profile("sha256:" + "c" * 64)),
        "java": FakeRunner(java_runtime_profile(DIGESTS["java"])),
        "kotlin": FakeRunner(kotlin_runtime_profile(DIGESTS["kotlin"])),
        "go": FakeRunner(go_runtime_profile(DIGESTS["go"])),
        "rust": FakeRunner(rust_runtime_profile(DIGESTS["rust"])),
        "c": FakeRunner(c_runtime_profile(DIGESTS["c"])),
        "cpp": FakeRunner(cpp_runtime_profile(DIGESTS["cpp"])),
    }
    result = TestingAgent().execute([], runners, TestingWorkspace(files, list(files), SOURCE, "n" * 64))
    assert result.status == "passed"
    assert [item.language for item in result.language_results] == list(runners)
    assert all(item.test_status == "passed" for item in result.language_results)
    assert sum(len(item.phases) for item in result.language_results) == 19
