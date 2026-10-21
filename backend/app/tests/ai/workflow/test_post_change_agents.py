import pytest

from ai.agents.impact_analyzer import ImpactAnalyzerAgent
from ai.agents.post_change_schemas import (
    DocumentationAgentOutput,
    ReviewAgentOutput,
    TestCommandResult as CommandResult,
)
from ai.agents.review_agent import ReviewAgent
from ai.agents.testing_agent import TestingAgent, TestingWorkspace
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


def test_testing_agent_never_fabricates_execution_or_coverage():
    result = TestingAgent().analyze(_changes())

    assert result.status == "not_run"
    assert result.commands == []
    assert result.coverage_percent is None
    assert result.regression_status == "not_run"


class FakeRunner:
    def run(self, artifacts, commands):
        assert artifacts["test_auth.py"].startswith("def test_login")
        assert commands[-1][-1] == "test_auth.py"
        return [
            CommandResult(
                command=" ".join(command), status="passed", exit_code=0,
                duration_ms=5, output="ok",
            )
            for command in commands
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
