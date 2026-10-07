import pytest

from ai.agents.coding_agent import CodingAgent, CodeChangeResult
from ai.agents.repository_analyzer.schemas import FileRelationship, FileRelevance, RelevantFile
from ai.graph.state import (
    DevPilotState,
    ExecutableTask,
    RepositoryUnderstanding,
    TaskStatus,
    WorkflowStage,
)
from ai.llm.mock_client import MockLLMClient
from ai.memory.context_manager import ContextManager
from ai.prompts.coding_agent import build_coding_prompt
from ai.context.issue_context import RepositoryContext


def _make_state() -> DevPilotState:
    return DevPilotState(
        repository=RepositoryContext(
            owner="owner",
            name="repo",
            full_name="owner/repo",
            language="Python",
            default_branch="main",
            description="Test repo",
        ),
        issue={"number": 10, "title": "Crash on empty user"},
        repository_understanding=RepositoryUnderstanding(
            summary="FastAPI backend with auth service.",
            frameworks=["FastAPI", "SQLAlchemy"],
            relevant_files=[
                RelevantFile(
                    path="app/auth.py",
                    relevance=FileRelevance.HIGH,
                    role="Authentication logic",
                    reason="Handles user authentication",
                    confidence=0.95,
                ),
                RelevantFile(
                    path="app/unrelated.py",
                    relevance=FileRelevance.LOW,
                    role="Unrelated helper",
                    reason="Not related to task",
                    confidence=0.2,
                ),
            ],
            relationships=[
                FileRelationship(
                    source="app/auth.py",
                    target="app/unrelated.py",
                    kind="imports",
                    description="Imports helper",
                )
            ],
        ),
        tasks=[
            ExecutableTask(
                id="T1",
                title="Handle empty user in auth",
                description="Add validation check for empty user",
                type="bug_fix",
                priority="high",
                estimated_complexity="low",
                related_files=["app/auth.py"],
                expected_outcome="Raise 401 when user is empty",
                status=TaskStatus.READY,
            ),
            ExecutableTask(
                id="T2",
                title="Update docs",
                description="Update readme",
                type="documentation",
                priority="low",
                estimated_complexity="low",
                related_files=["README.md"],
                expected_outcome="Updated readme",
                status=TaskStatus.PENDING,
            ),
        ],
        file_contents={"app/auth.py": "def authenticate(user): pass\n"},
    )


def test_context_manager_coding_slice_is_bounded():
    state = _make_state()
    cm = ContextManager()

    slice_t1 = cm.for_stage(WorkflowStage.CODING, state, "T1")

    assert slice_t1["repository"]["full_name"] == "owner/repo"
    assert slice_t1["issue"]["number"] == 10
    assert slice_t1["task"]["id"] == "T1"

    # Only app/auth.py should be in files, NOT app/unrelated.py
    file_paths = [f["path"] for f in slice_t1.get("files", [])]
    assert "app/auth.py" in file_paths
    assert "app/unrelated.py" not in file_paths

    # Content should be injected
    auth_file = next(f for f in slice_t1["files"] if f["path"] == "app/auth.py")
    assert auth_file["content"] == "def authenticate(user): pass\n"

    # Relationships between app/auth.py and app/unrelated.py should be excluded
    # because app/unrelated.py is not in T1's wanted files
    assert slice_t1.get("relationships") == []


def test_build_coding_prompt_contains_task_and_files():
    state = _make_state()
    slice_t1 = ContextManager().for_stage(WorkflowStage.CODING, state, "T1")

    prompt = build_coding_prompt(slice_t1)

    assert "## Repository Context" in prompt
    assert "owner/repo" in prompt
    assert "## Issue Context" in prompt
    assert "#10: Crash on empty user" in prompt
    assert "## Assigned Executable Task" in prompt
    assert "T1" in prompt
    assert "app/auth.py" in prompt
    assert "def authenticate(user): pass" in prompt


@pytest.mark.asyncio
async def test_coding_agent_executes_with_bounded_context():
    state = _make_state()
    slice_t1 = ContextManager().for_stage(WorkflowStage.CODING, state, "T1")
    agent = CodingAgent(MockLLMClient())

    result = await agent.generate_code_change(slice_t1)

    assert isinstance(result, CodeChangeResult)
    assert result.task_id == "T1"
    assert len(result.files) > 0
