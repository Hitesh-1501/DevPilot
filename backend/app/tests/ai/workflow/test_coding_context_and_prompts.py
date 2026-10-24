from ai.agents.repository_analyzer.schemas import FileRelevance, RelevantFile
from ai.graph.state import ExecutableTask, RepositoryUnderstanding, TaskStatus, WorkflowStage
from ai.memory.context_manager import ContextManager
from ai.prompts.coding_agent import build_coding_prompt
from app.tests.ai.workflow.helpers import make_state


def test_verified_original_reaches_bounded_coding_prompt():
    state = make_state()
    state["tasks"] = [ExecutableTask(
        id="T1", title="Fix auth", description="Fix auth", type="backend", priority="high",
        estimated_complexity="small", related_files=["src/auth.py"], related_files_verified=True,
        expected_outcome="Auth works", status=TaskStatus.READY, order=1,
    )]
    state["current_task_id"] = "T1"
    state["source_revision"] = "a" * 40
    state["issue"]["body"] = "reported requirement " * 400
    state["file_contents"] = {"src/auth.py": "def login():\n    return False\n", "src/unrelated.py": "secret"}
    state["repository_understanding"] = RepositoryUnderstanding(
        summary="Auth service", relevant_files=[RelevantFile(
            path="src/auth.py", relevance=FileRelevance.HIGH, role="auth", reason="task target", confidence=.9)])

    context = ContextManager().for_stage(WorkflowStage.CODING, state, "T1")
    assert [item["path"] for item in context["files"]] == ["src/auth.py"]
    assert context["files"][0]["content"] == "def login():\n    return False\n"
    assert len(context["issue_body"]) == 6000
    prompt = build_coding_prompt(context)
    assert "def login()" in prompt and "src/unrelated.py" not in prompt
    assert "a" * 40 in prompt
    assert "requirement_evidence" in prompt and "clarification_required" in prompt
