"""Opt-in real Docker fixtures; never execute without administrator-provisioned images."""
import os

import pytest

from ai.execution import (
    DockerTestRunner,
    build_execution_plan,
    c_runtime_profile,
    cpp_runtime_profile,
    go_runtime_profile,
    java_runtime_profile,
    kotlin_runtime_profile,
    rust_runtime_profile,
    workspace_digest,
)


SOURCE = "d" * 40
CASES = (
    ("java", java_runtime_profile, {"A.java": "final class A {}"}, {"A.java": "final class A {"}),
    ("kotlin", kotlin_runtime_profile, {"A.kt": "class A"}, {"A.kt": "class"}),
    ("go", go_runtime_profile, {"a.go": "package a\nfunc A() int { return 1 }"}, {"a.go": "package a\nfunc"}),
    ("rust", rust_runtime_profile, {"a.rs": "pub fn a() -> i32 { 1 }"}, {"a.rs": "pub fn"}),
    ("c", c_runtime_profile, {"a.c": "int a(void){return 1;}"}, {"a.c": "int a("}),
    ("cpp", cpp_runtime_profile, {"a.cpp": "int a(){return 1;}"}, {"a.cpp": "int a("}),
)
TEST_CASES = (
    ("java", java_runtime_profile,
     {"ValueTest.java": "public final class ValueTest { public static void main(String[] a) {} }"},
     {"ValueTest.java": "public final class ValueTest { public static void main(String[] a) { throw new AssertionError(); } }"},
     "java_test"),
    ("kotlin", kotlin_runtime_profile,
     {"ValueTest.kt": "fun main() { check(true) }"},
     {"ValueTest.kt": "fun main() { check(false) }"},
     "kotlin_test"),
    ("go", go_runtime_profile,
     {"value.go": "package value\nfunc Value() int { return 1 }",
      "value_test.go": "package value\nimport \"testing\"\nfunc TestValue(t *testing.T) { if Value()!=1 { t.Fail() } }"},
     {"value.go": "package value\nfunc Value() int { return 1 }",
      "value_test.go": "package value\nimport \"testing\"\nfunc TestValue(t *testing.T) { if Value()!=2 { t.Fail() } }"},
     "go_test"),
    ("rust", rust_runtime_profile,
     {"value.rs": "#[test]\nfn value() { assert_eq!(1, 1); }"},
     {"value.rs": "#[test]\nfn value() { assert_eq!(1, 2); }"},
     "rust_test"),
    ("c", c_runtime_profile,
     {"value_test.c": "int main(void){return 0;}"},
     {"value_test.c": "int main(void){return 1;}"},
     "c_test"),
    ("cpp", cpp_runtime_profile,
     {"value_test.cpp": "int main(){return 0;}"},
     {"value_test.cpp": "int main(){return 1;}"},
     "cpp_test"),
)


def _profile(language, factory):
    if os.getenv("RUN_COMPILED_DOCKER_RUNNER_TESTS") != "1":
        pytest.skip("real compiled-language Docker fixtures require explicit opt-in")
    digest = os.getenv(f"TEST_RUNNER_{language.upper()}_IMAGE_DIGEST")
    if not digest:
        pytest.skip(f"no approved immutable {language} runner image configured")
    return factory(digest)


def _run(language, factory, artifacts):
    profile = _profile(language, factory)
    digest = workspace_digest(SOURCE, artifacts)
    plan = build_execution_plan(profile, artifacts, source_revision=SOURCE, workspace=digest)
    return DockerTestRunner(profile).run(
        artifacts, plan, source_revision=SOURCE, workspace_digest=digest,
    )


@pytest.mark.parametrize("language,factory,valid,invalid", CASES)
def test_real_compiler_success(language, factory, valid, invalid):
    results = _run(language, factory, valid)
    assert results and all(item.status == "passed" for item in results), [
        (item.phase, item.status, item.output) for item in results
    ]
    assert all(item.cleanup_succeeded is True for item in results)


@pytest.mark.parametrize("language,factory,valid,invalid", CASES)
def test_real_compiler_failure(language, factory, valid, invalid):
    results = _run(language, factory, invalid)
    assert results[-1].status == "failed"
    assert results[-1].exit_code not in {None, 0}


@pytest.mark.parametrize("language,factory,passing,failing,phase", TEST_CASES)
def test_real_automated_test_success(language, factory, passing, failing, phase):
    results = _run(language, factory, passing)
    assert results[-1].phase == phase, [(item.phase, item.status, item.output) for item in results]
    assert results[-1].status == "passed"
    assert results[-1].cleanup_succeeded is True


@pytest.mark.parametrize("language,factory,passing,failing,phase", TEST_CASES)
def test_real_automated_test_failure(language, factory, passing, failing, phase):
    results = _run(language, factory, failing)
    assert results[-1].phase == phase, [(item.phase, item.status, item.output) for item in results]
    assert results[-1].status == "failed"
    assert results[-1].exit_code not in {None, 0}
    assert results[-1].cleanup_succeeded is True
