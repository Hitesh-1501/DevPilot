from dataclasses import replace

import pytest

from ai.agents.post_change_schemas import TestCommandResult as CommandResult
from ai.agents.testing_agent import TestingAgent, TestingWorkspace
from ai.execution import (
    DockerExecutionError,
    DockerTestRunner,
    ExecutionPlanError,
    build_javascript_execution_plan,
    build_typescript_execution_plan,
    detect_languages,
    javascript_runtime_profile,
    python_runtime_profile,
    typescript_runtime_profile,
    workspace_digest,
)
from ai.execution.docker_runner import _node_summary_count


JS_DIGEST = "sha256:" + "b" * 64
TS_DIGEST = "sha256:" + "c" * 64


def test_javascript_profile_rejects_mutable_or_missing_images():
    for value in (None, "", "node:22", "sha256:short"):
        with pytest.raises(ValueError, match="sha256"):
            javascript_runtime_profile(value)


def test_javascript_plan_has_bounded_syntax_and_builtin_tests_only():
    profile = javascript_runtime_profile(JS_DIGEST)
    artifacts = {f"src/file-{index}.js": "module.exports = 1;" for index in range(15)}
    artifacts["src/math.test.mjs"] = "import test from 'node:test';"
    with pytest.raises(ExecutionPlanError, match="12-file bound"):
        build_javascript_execution_plan(profile, artifacts)

    bounded = {key: value for key, value in list(artifacts.items())[:12]}
    plan = build_javascript_execution_plan(profile, bounded)
    assert len([step for step in plan.steps if step.phase == "syntax"]) == 12
    assert all(step.argv[:2] == ("node", "--check") for step in plan.steps if step.phase == "syntax")
    assert not any(token in {"npm", "npx", "yarn", "pnpm"} for step in plan.steps for token in step.argv)


def test_javascript_commonjs_and_esm_modes_use_staged_package_evidence():
    profile = javascript_runtime_profile(JS_DIGEST)
    esm = {"package.json": '{"type":"module","scripts":{"test":"do-not-run"}}', "src/app.js": "export const x = 1;"}
    commonjs = {"src/app.cjs": "module.exports = 1;", "src/app.test.mjs": "import test from 'node:test';"}

    assert build_javascript_execution_plan(profile, esm).steps[0].argv == ("node", "--check", "src/app.js")
    cjs_plan = build_javascript_execution_plan(profile, commonjs)
    assert cjs_plan.steps[-1].argv[:3] == ("node", "--test", "--test-reporter=tap")
    with pytest.raises(ExecutionPlanError, match="valid JSON"):
        build_javascript_execution_plan(profile, {"package.json": "// invalid", "app.js": "export {}"})


def test_node_tap_counts_are_parsed_only_from_summary_lines():
    output = "ok 1 - works\n# tests 2\n# pass 1\n# fail 1\n# skipped 0\n"
    assert _node_summary_count(output, "pass") == 1
    assert _node_summary_count(output, "fail") == 1
    assert _node_summary_count(output, "skipped") == 0


@pytest.mark.parametrize("config, message", [
    (None, "requires an approved staged"),
    ('{"extends":"../base.json","files":["app.ts"]}', "Unsupported tsconfig field"),
    ('{"include":["**/*.ts"],"files":["app.ts"]}', "include/exclude"),
    ('{"compilerOptions":{"paths":{"x":["../x"]}},"files":["app.ts"]}', "compiler option"),
    ('{"files":["../escape.ts"]}', "outside the approved workspace"),
])
def test_typescript_rejects_missing_or_escaping_configuration(config, message):
    profile = typescript_runtime_profile(TS_DIGEST)
    artifacts = {"app.ts": "export const value: number = 1;"}
    if config is not None:
        artifacts["tsconfig.json"] = config
    with pytest.raises(ExecutionPlanError, match=message):
        build_typescript_execution_plan(profile, artifacts)


def test_typescript_plan_is_exact_and_tsx_is_explicitly_bounded():
    profile = typescript_runtime_profile(TS_DIGEST)
    artifacts = {
        "app.ts": "export const value: number = 1;",
        "view.tsx": "export const View = () => <div />;",
        "tsconfig.json": '{"compilerOptions":{"strict":true,"jsx":"react-jsx"},"files":["app.ts","view.tsx"]}',
    }
    plan = build_typescript_execution_plan(profile, artifacts)
    assert plan.steps[0].argv == ("tsc", "--noEmit", "--pretty", "false", "--incremental", "false", "--project", "tsconfig.json")
    assert plan.steps[0].selected_files == ("app.ts", "view.tsx")


def test_typescript_test_entry_is_emitted_and_executed_with_exact_server_commands():
    profile = typescript_runtime_profile(TS_DIGEST)
    artifacts = {
        "math.ts": "export const add = (a: number, b: number) => a + b;",
        "math.test.ts": "import { add } from './math'; if (add(1, 2) !== 3) throw new Error('failed');",
        "tsconfig.json": '{"compilerOptions":{"strict":true},"files":["math.ts","math.test.ts"]}',
    }
    plan = build_typescript_execution_plan(profile, artifacts)
    assert [step.phase for step in plan.steps] == ["typecheck", "compilation", "typescript_test"]
    assert plan.steps[1].argv == (
        "tsc", "--pretty", "false", "--incremental", "false", "--project", "tsconfig.json",
        "--noEmit", "false", "--noEmitOnError", "true", "--module", "commonjs",
        "--moduleResolution", "node", "--target", "ES2022", "--outDir", "/scratch/typescript",
        "--rootDir", ".", "--sourceMap", "false", "--declaration", "false",
    )
    assert plan.steps[2].argv == ("node", "/scratch/typescript/math.test.js")
    assert plan.steps[2].selected_files == ("math.test.ts",)


@pytest.mark.parametrize("source, message", [
    ("import fs from 'node:fs';", "relative imports only"),
    ("import { x } from '../outside';", "escapes the bounded workspace"),
    ("import { x } from './missing';", "not an approved staged source"),
])
def test_typescript_test_runtime_rejects_external_or_unverified_imports(source, message):
    profile = typescript_runtime_profile(TS_DIGEST)
    artifacts = {
        "src/value.test.ts": source,
        "tsconfig.json": '{"files":["src/value.test.ts"]}',
    }
    with pytest.raises(ExecutionPlanError, match=message):
        build_typescript_execution_plan(profile, artifacts)


def test_typescript_without_eligible_test_files_remains_typecheck_only():
    profile = typescript_runtime_profile(TS_DIGEST)
    artifacts = {"value.ts": "export const value = 1;", "tsconfig.json": '{"files":["value.ts"]}'}
    assert [step.phase for step in build_typescript_execution_plan(profile, artifacts).steps] == ["typecheck"]


def test_typescript_config_cannot_hide_an_unlisted_staged_source():
    profile = typescript_runtime_profile(TS_DIGEST)
    artifacts = {
        "listed.ts": "export const listed = true;", "hidden.ts": "export const hidden = true;",
        "tsconfig.json": '{"files":["listed.ts"]}',
    }
    with pytest.raises(ExecutionPlanError, match="every staged TypeScript source"):
        build_typescript_execution_plan(profile, artifacts)


def test_detection_is_ordered_and_preserves_unsupported_files():
    artifacts = {"a.py": "", "b.js": "", "c.ts": "", "d.kt": ""}
    detected = detect_languages(artifacts, ["d.kt", "c.ts", "a.py", "b.js"])
    assert [item.language for item in detected] == ["python", "javascript", "typescript", "kotlin"]
    assert detected[-1].supported is True
    assert detected[-1].profile_id == "kotlin-jvm-kotlinc"


class FakeLanguageRunner:
    def __init__(self, profile, failing_phase=None, output=""):
        self.profile = profile
        self.failing_phase = failing_phase
        self.output = output

    def run(self, artifacts, plan, **kwargs):
        assert kwargs["source_revision"] == plan.source_revision
        assert kwargs["workspace_digest"] == plan.workspace_digest
        results = []
        for step in plan.steps:
            failed = step.phase == self.failing_phase
            results.append(CommandResult(
                command=" ".join(step.argv), argv=list(step.argv), phase=step.phase,
                language=self.profile.language, selected_files=list(step.selected_files),
                status="failed" if failed else "passed", exit_code=1 if failed else 0,
                duration_ms=2, output=self.output if failed else "ok",
                cleanup_attempted=True, cleanup_succeeded=True,
                passed_count=1 if step.phase in {"pytest", "node_test"} and not failed else None,
                failed_count=1 if step.phase in {"pytest", "node_test"} and failed else None,
            ))
            if failed:
                break
        return results


def _mixed_workspace():
    files = {
        "test_app.py": "def test_ok(): assert True\n",
        "web/util.test.js": "const test = require('node:test');",
        "types.ts": "export const value: number = 1;",
        "tsconfig.json": '{"compilerOptions":{"strict":true},"files":["types.ts"]}',
        "Main.kt": "fun main() = Unit",
    }
    return TestingWorkspace(files=files, changed_files=list(files), source_revision="a" * 40, digest="d" * 64)


def test_mixed_language_failure_and_unsupported_evidence_cannot_be_hidden():
    workspace = _mixed_workspace()
    runners = {
        "python": FakeLanguageRunner(python_runtime_profile("sha256:" + "a" * 64)),
        "javascript": FakeLanguageRunner(javascript_runtime_profile(JS_DIGEST)),
        "typescript": FakeLanguageRunner(typescript_runtime_profile(TS_DIGEST), failing_phase="typecheck", output="TS2307: missing type"),
    }
    result = TestingAgent().execute([], runners, workspace)

    assert result.status == "failed"
    assert result.evidence_schema_version == 4
    assert [item.language for item in result.language_results] == ["python", "javascript", "typescript", "kotlin"]
    assert result.language_results[2].reason_code == "dependency_unavailable"
    assert result.language_results[3].reason_code == "runner_unavailable"


def test_missing_one_profile_is_partial_not_success():
    workspace = _mixed_workspace()
    result = TestingAgent().execute([], {
        "python": FakeLanguageRunner(python_runtime_profile("sha256:" + "a" * 64)),
        "javascript": FakeLanguageRunner(javascript_runtime_profile(JS_DIGEST)),
    }, workspace)
    assert result.status == "not_run"
    assert next(item for item in result.language_results if item.language == "typescript").reason_code == "runner_unavailable"


def test_javascript_test_failure_blocks_aggregate_success():
    files = {"util.test.cjs": "const test = require('node:test');"}
    workspace = TestingWorkspace(files=files, changed_files=list(files), source_revision="a" * 40, digest="d" * 64)
    result = TestingAgent().execute([], {
        "javascript": FakeLanguageRunner(javascript_runtime_profile(JS_DIGEST), failing_phase="node_test", output="# tests 1\n# pass 0\n# fail 1\n"),
    }, workspace)
    assert result.status == "failed"
    assert result.regression_status == "failed"
    assert result.language_results[0].reason_code == "test_failure"


def test_typescript_success_is_typecheck_only_not_test_success():
    files = {"types.ts": "export const value: number = 1;", "tsconfig.json": '{"files":["types.ts"]}'}
    workspace = TestingWorkspace(files=files, changed_files=list(files), source_revision="a" * 40, digest="d" * 64)
    result = TestingAgent().execute([], {
        "typescript": FakeLanguageRunner(typescript_runtime_profile(TS_DIGEST)),
    }, workspace)
    assert result.status == "not_run"
    assert result.language_results[0].compile_status == "passed"
    assert result.language_results[0].test_status == "not_run"


def test_typescript_entry_point_execution_is_aggregated_as_actual_test():
    files = {
        "value.test.ts": "if (1 + 1 !== 2) throw new Error('failed');",
        "tsconfig.json": '{"files":["value.test.ts"]}',
    }
    workspace = TestingWorkspace(files=files, changed_files=list(files), source_revision="a" * 40, digest="d" * 64)
    result = TestingAgent().execute([], {
        "typescript": FakeLanguageRunner(typescript_runtime_profile(TS_DIGEST)),
    }, workspace)
    assert result.status == "passed"
    assert result.regression_status == "passed"
    assert result.language_results[0].test_status == "passed"
    assert result.language_results[0].reason_code == "completed"


def test_runner_rejects_forged_source_and_workspace_binding():
    profile = javascript_runtime_profile(JS_DIGEST)
    artifacts = {"app.js": "module.exports = 1;"}
    digest = workspace_digest("a" * 40, artifacts)
    plan = build_javascript_execution_plan(profile, artifacts, source_revision="a" * 40, workspace=digest)
    runner = DockerTestRunner(profile)
    with pytest.raises(DockerExecutionError, match="workspace digest"):
        runner._validate_plan(plan, artifacts, source_revision="b" * 40, expected_workspace_digest="d" * 64)
    with pytest.raises(DockerExecutionError, match="server-owned"):
        runner._validate_plan(replace(plan, image_digest="sha256:" + "e" * 64), artifacts,
                              source_revision="a" * 40, expected_workspace_digest=digest)
