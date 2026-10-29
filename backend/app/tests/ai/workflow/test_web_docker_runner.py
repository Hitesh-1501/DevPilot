from __future__ import annotations

import os

import pytest

from ai.execution import (
    DockerTestRunner,
    build_javascript_execution_plan,
    build_typescript_execution_plan,
    javascript_runtime_profile,
    typescript_runtime_profile,
    workspace_digest,
)


pytestmark = [
    pytest.mark.docker_runner,
    pytest.mark.skipif(
        os.environ.get("RUN_WEB_DOCKER_RUNNER_TESTS") != "1",
        reason="Set RUN_WEB_DOCKER_RUNNER_TESTS=1 only after provisioning approved local web runner images.",
    ),
]


def _run(runner, artifacts, builder):
    source_revision = "a" * 40
    digest = workspace_digest(source_revision, artifacts)
    plan = builder(runner.profile, artifacts, source_revision=source_revision, workspace=digest)
    return runner.run(artifacts, plan, source_revision=source_revision, workspace_digest=digest)


def test_javascript_commonjs_and_esm_builtin_tests_run_in_isolation():
    runner = DockerTestRunner(javascript_runtime_profile(os.environ.get("TEST_RUNNER_JAVASCRIPT_IMAGE_DIGEST")))
    artifacts = {
        "common.test.cjs": "const test=require('node:test');const assert=require('node:assert');test('cjs',()=>assert.equal(2,2));",
        "module.test.mjs": "import test from 'node:test';import assert from 'node:assert';test('esm',()=>assert.equal(2,2));",
    }
    results = _run(runner, artifacts, build_javascript_execution_plan)
    assert results[-1].status == "passed"
    assert results[-1].passed_count == 2


def test_javascript_builtin_test_failure_is_measured():
    runner = DockerTestRunner(javascript_runtime_profile(os.environ.get("TEST_RUNNER_JAVASCRIPT_IMAGE_DIGEST")))
    artifacts = {"failure.test.cjs": "const test=require('node:test');test('fails',()=>{throw new Error('expected');});"}
    results = _run(runner, artifacts, build_javascript_execution_plan)
    assert results[-1].status == "failed"
    assert results[-1].failed_count == 1


def test_typescript_typecheck_runs_without_claiming_tests():
    runner = DockerTestRunner(typescript_runtime_profile(os.environ.get("TEST_RUNNER_TYPESCRIPT_IMAGE_DIGEST")))
    artifacts = {
        "types.ts": "export const value: number = 1;",
        "tsconfig.json": '{"compilerOptions":{"strict":true},"files":["types.ts"]}',
    }
    results = _run(runner, artifacts, build_typescript_execution_plan)
    assert len(results) == 1
    assert results[0].phase == "typecheck"
    assert results[0].status == "passed"
    assert results[0].passed_count is None


def test_typescript_bounded_entry_point_test_executes_after_emit():
    runner = DockerTestRunner(typescript_runtime_profile(os.environ.get("TEST_RUNNER_TYPESCRIPT_IMAGE_DIGEST")))
    artifacts = {
        "value.ts": "export const value = () => 1;",
        "value.test.ts": "import { value } from './value'; if (value() !== 1) throw new Error('failed');",
        "tsconfig.json": '{"compilerOptions":{"strict":true},"files":["value.ts","value.test.ts"]}',
    }
    results = _run(runner, artifacts, build_typescript_execution_plan)
    assert [item.phase for item in results] == ["typecheck", "compilation", "typescript_test"]
    assert results[-1].status == "passed"
    assert results[-1].passed_count is None


def test_typescript_bounded_entry_point_failure_is_not_reported_as_passed():
    runner = DockerTestRunner(typescript_runtime_profile(os.environ.get("TEST_RUNNER_TYPESCRIPT_IMAGE_DIGEST")))
    artifacts = {
        "value.test.ts": "throw new Error('expected failure');",
        "tsconfig.json": '{"compilerOptions":{"strict":true},"files":["value.test.ts"]}',
    }
    results = _run(runner, artifacts, build_typescript_execution_plan)
    assert results[-1].phase == "typescript_test"
    assert results[-1].status == "failed"
    assert results[-1].exit_code not in {None, 0}
