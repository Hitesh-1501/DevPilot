import pytest

from ai.agents.impact_analyzer import ImpactAnalyzerAgent
from ai.agents.post_change_schemas import (
    DocumentationAgentOutput,
    ReviewAgentOutput,
    TestCommandResult as CommandResult,
)
from ai.agents.review_agent import ReviewAgent
from ai.agents.testing_agent import TestingAgent, TestingWorkspace
from ai.execution import DockerExecutionError, build_python_execution_plan, python_runtime_profile
from ai.documentation.main import DocumentationAgent
from ai.llm.base import LLMClient


class PostChangeLLM(LLMClient):
    @property
    def model_name(self):
        return "deterministic-review"

    async def generate_structured(self, *, system_prompt, user_prompt, response_model):
        if response_model is ReviewAgentOutput:
            return response_model.model_validate({
                "summary": "The bounded patch was reviewed.",
                "findings": [{
                    "category": "maintainability", "severity": "low",
                    "title": "Keep the guard focused", "description": "The change is local.",
                    "path": "src/auth.py", "recommendation": "Retain focused tests.",
                }],
                "maintainability_score": 8,
                "maintainability_rationale": "Small evidence-backed change.",
            })
        if response_model is DocumentationAgentOutput:
            return response_model.model_validate({
                "pr_title": "Guard authentication input",
                "pr_description": "## Summary\nGuard input.\n\n## Implementation\nUpdated auth.\n\n## Testing\nNot run.\n\n## Risks\nLow.",
                "changelog": "Guard authentication input.",
            })
        raise NotImplementedError(response_model)


def _changes():
    return [{
        "task_id": "T1", "summary": "Update auth", "risk_notes": None,
        "files": [
            {"path": "src/auth.py", "action": "modify", "explanation": "Guard input",
             "original_content": "def login(): pass\n", "new_content": "def login(): return True\n",
             "patch": "--- a/src/auth.py\n+++ b/src/auth.py\n@@ -1 +1 @@\n-def login(): pass\n+def login(): return True\n"},
            {"path": "package.json", "action": "modify", "explanation": "Add validator",
             "original_content": '{"dependencies":{"react":"1"}}',
             "new_content": '{"dependencies":{"react":"2","zod":"3"}}',
             "patch": "--- a/package.json\n+++ b/package.json\n"},
        ],
    }]


def test_impact_is_derived_from_verified_relationships_and_manifests():
    result = ImpactAnalyzerAgent().analyze(_changes(), {"relationships": [{
        "source": "src/auth.py", "target": "src/session.py", "kind": "import",
        "description": "auth imports session",
    }]})

    assert result.modified_modules == ["package.json", "src/auth.py"]
    assert result.changed_files == ["package.json", "src/auth.py"]
    assert result.affected_components[0].evidence_path == "src/session.py"
    assert {(item.dependency, item.action) for item in result.dependency_changes} == {
        ("react", "changed"), ("zod", "added")
    }


def test_impact_normalizes_repository_relationship_paths_without_inventing_links():
    result = ImpactAnalyzerAgent().analyze(_changes(), {"relationships": [{
        "source": ".\\src\\auth.py", "target": ".\\src\\session.py", "kind": "imports",
        "description": "auth imports session",
    }]})

    assert result.changed_files == ["package.json", "src/auth.py"]
    assert [(item.changed_path, item.evidence_path) for item in result.affected_components] == [
        ("src/auth.py", "src/session.py")
    ]


def test_impact_keeps_changed_files_when_no_cross_file_relationship_matches():
    result = ImpactAnalyzerAgent().analyze(_changes(), {"relationships": []})

    assert result.changed_files == ["package.json", "src/auth.py"]
    assert result.affected_components == []
    assert "No repository-verified cross-file relationships" in result.warnings[0]


@pytest.mark.parametrize("path,before,after,dependency", [
    ("pyproject.toml", '[project]\ndependencies=["httpx==1"]', '[project]\ndependencies=["httpx==2"]', "httpx"),
    ("requirements.txt", "httpx==1", "httpx==2", "httpx"),
    ("go.mod", "module example\nrequire x.dev/lib v1.0.0", "module example\nrequire x.dev/lib v1.1.0", "x.dev/lib"),
    ("Cargo.toml", '[dependencies]\nserde="1"', '[dependencies]\nserde="2"', "serde"),
    ("pom.xml", "<project><dependencies><dependency><groupId>a</groupId><artifactId>b</artifactId><version>1</version></dependency></dependencies></project>", "<project><dependencies><dependency><groupId>a</groupId><artifactId>b</artifactId><version>2</version></dependency></dependencies></project>", "compile:a:b"),
])
def test_impact_parses_supported_manifests_with_before_after_evidence(path, before, after, dependency):
    result = ImpactAnalyzerAgent().analyze([{"files": [{
        "path": path, "original_content": before, "new_content": after,
    }]}], {"relationships": []})

    assert result.manifest_analyses[0].status == "parsed"
    expected_before, expected_after = (
        ("v1.0.0", "v1.1.0") if path == "go.mod" else
        ("==1", "==2") if path in {"pyproject.toml", "requirements.txt"} else ("1", "2")
    )
    assert [(item.dependency, item.before, item.after) for item in result.dependency_changes] == [
        (dependency, expected_before, expected_after)
    ]


def test_impact_labels_malformed_and_unsupported_manifests_without_inference():
    result = ImpactAnalyzerAgent().analyze([{"files": [
        {"path": "pyproject.toml", "original_content": "[project", "new_content": "[project"},
        {"path": "build.gradle.kts", "original_content": "dependencies {}", "new_content": "dependencies { mystery() }"},
    ]}], {"relationships": []})

    assert {(item.path, item.status) for item in result.manifest_analyses} == {
        ("pyproject.toml", "malformed"), ("build.gradle.kts", "unsupported")
    }
    assert result.dependency_changes == []


def test_testing_agent_never_fabricates_execution_or_coverage():
    result = TestingAgent().analyze(_changes())

    assert result.status == "not_run"
    assert result.commands == []
    assert result.coverage_percent is None
    assert result.regression_status == "not_run"


class FakeRunner:
    profile = python_runtime_profile("sha256:" + "a" * 64)

    def run(self, artifacts, plan, **kwargs):
        assert artifacts["test_auth.py"].startswith("def test_login")
        assert plan == build_python_execution_plan(
            self.profile, artifacts, source_revision=kwargs["source_revision"],
            workspace=kwargs["workspace_digest"],
        )
        assert plan.steps[-1].selected_files[-1] == "test_auth.py"
        return [
            CommandResult(
                command=" ".join(step.argv), argv=list(step.argv), phase=step.phase,
                selected_files=list(step.selected_files), status="passed", exit_code=0,
                duration_ms=5, output="ok",
            )
            for step in plan.steps
        ]


def test_testing_agent_records_measured_isolated_execution():
    changes = [{
        "files": [{
            "path": "test_auth.py", "action": "modify",
            "new_content": "def test_login():\n    assert True\n",
        }],
    }]

    workspace = TestingWorkspace(
        files={"test_auth.py": "def test_login():\n    assert True\n"},
        changed_files=["test_auth.py"],
        source_revision="a" * 40,
        digest="b" * 64,
    )
    result = TestingAgent().execute(changes, FakeRunner(), workspace)

    assert result.status == "passed"
    assert result.regression_status == "passed"
    assert len(result.commands) == 2
    assert all(command.status == "passed" for command in result.commands)
    assert result.coverage_percent is None
    assert result.proposal_verification == "verified"
    assert result.workspace_digest == "b" * 64
    assert result.evidence_schema_version == 4
    assert result.runtime_profile_id == "python-pytest"
    assert result.compile_phase is not None
    assert result.test_phase is not None


class CompileOnlyRunner(FakeRunner):
    def run(self, artifacts, plan, **kwargs):
        step = plan.steps[0]
        return [CommandResult(
            command=" ".join(step.argv), argv=list(step.argv), phase=step.phase,
            status="passed", exit_code=0, duration_ms=4, output="",
            cleanup_attempted=True, cleanup_succeeded=True,
        )]


def test_python_compile_without_eligible_pytest_remains_not_run():
    workspace = TestingWorkspace(
        files={"src/app.py": "value = 1\n"}, changed_files=["src/app.py"],
        source_revision="a" * 40, digest="b" * 64,
    )
    result = TestingAgent().execute(
        [{"files": [{"path": "src/app.py", "action": "modify", "new_content": "value = 1\n"}]}],
        CompileOnlyRunner(), workspace,
    )

    assert result.status == "not_run"
    assert result.regression_status == "not_run"
    assert result.compile_phase.status == "passed"
    assert result.test_phase is None


class CompileFailureRunner(FakeRunner):
    def run(self, artifacts, plan, **kwargs):
        step = plan.steps[0]
        return [CommandResult(
            command=" ".join(step.argv), argv=list(step.argv), phase=step.phase,
            status="failed", exit_code=1, duration_ms=4, output="SyntaxError",
            cleanup_attempted=True, cleanup_succeeded=True,
        )]


def test_compilation_failure_does_not_claim_pytest_ran():
    workspace = TestingWorkspace(
        files={"test_app.py": "invalid syntax"}, changed_files=["test_app.py"],
        source_revision="a" * 40, digest="b" * 64,
    )
    result = TestingAgent().execute(
        [{"files": [{"path": "test_app.py", "action": "modify", "new_content": "invalid syntax"}]}],
        CompileFailureRunner(), workspace,
    )

    assert result.status == "failed"
    assert result.regression_status == "not_run"
    assert result.compile_phase.status == "failed"
    assert result.test_phase is None


class UnavailableRunner(FakeRunner):
    def run(self, artifacts, plan, **kwargs):
        raise DockerExecutionError("Docker engine unavailable")


def test_runner_unavailable_is_truthful_not_run_evidence():
    workspace = TestingWorkspace(
        files={"test_app.py": "def test_ok(): assert True\n"}, changed_files=["test_app.py"],
        source_revision="a" * 40, digest="b" * 64,
    )
    result = TestingAgent().execute(
        [{"files": [{"path": "test_app.py", "action": "modify", "new_content": "def test_ok(): assert True\n"}]}],
        UnavailableRunner(), workspace,
    )

    assert result.status == "not_run"
    assert result.commands == []
    assert result.runner_unavailable_reason == "Docker engine unavailable"


@pytest.mark.asyncio
async def test_review_and_documentation_are_structured_and_preview_only():
    llm = PostChangeLLM()
    review = await ReviewAgent(llm).review(_changes(), {"modified_modules": ["src/auth.py"]})
    docs = await DocumentationAgent(llm).generate(
        issue={"number": 1, "title": "Login fails"}, changes=_changes(),
        impact={"modified_modules": ["src/auth.py"]},
        testing=TestingAgent().analyze(_changes()).model_dump(mode="json"),
        review=review.model_dump(mode="json"),
    )

    assert review.findings[0].path == "src/auth.py"
    assert review.model_used == "deterministic-review"
    assert docs.publication_status == "preview_only"
    assert "Testing" in docs.pr_description
