from ai.agents.repository_analyzer.schemas import FileRelationship, RelevantFile
from ai.agents.task_breakdown.main import TaskBreakdownAgent
from ai.graph.state import RepositoryUnderstanding, WorkflowStage
from ai.memory.context_manager import ContextManager
from app.tests.ai.workflow.helpers import (
    AUTH_FORM, AUTH_SERVICE, AUTH_STORE, PATHS, make_plan, make_state,
)


def _understanding():
    return RepositoryUnderstanding(
        summary="Login flow",
        analysis_mode="ai",
        source_paths=PATHS,
        relevant_files=[
            RelevantFile(path=AUTH_FORM, relevance="high", role="Form", reason="crash", confidence=0.9),
            RelevantFile(path=AUTH_SERVICE, relevance="medium", role="Service", reason="request", confidence=0.7),
            RelevantFile(path=AUTH_STORE, relevance="low", role="Store", reason="state", confidence=0.5),
        ],
        relationships=[
            FileRelationship(source=AUTH_FORM, target=AUTH_SERVICE, description="calls"),
            FileRelationship(source=AUTH_SERVICE, target=AUTH_STORE, description="updates"),
        ],
        task_files={"T1": [AUTH_FORM, AUTH_SERVICE]},
    )


def _state():
    state = make_state()
    state["repository_understanding"] = _understanding()
    state["tasks"] = TaskBreakdownAgent().break_down(
        make_plan(), state["analysis"], state["repository_understanding"]
    )
    return state


def test_repository_analysis_slice_has_issue_analysis_and_plan_essentials():
    context = ContextManager().for_stage(WorkflowStage.REPOSITORY_ANALYSIS, make_state())

    assert context["issue"]["title"] == "Login screen crashes"
    assert context["problem_summary"] and context["affected_areas"]
    assert [t["id"] for t in context["tasks"]] == ["T1", "T2", "T3"]
    assert "source_paths" not in context  # no raw repository data


def test_task_breakdown_slice_carries_verified_files_not_the_path_list():
    context = ContextManager().for_stage(WorkflowStage.TASK_BREAKDOWN, _state())

    assert [f["path"] for f in context["relevant_files"]][0] == AUTH_FORM
    assert context["task_files"] == {"T1": [AUTH_FORM, AUTH_SERVICE]}
    assert context["source_paths"] == []  # verified files exist, so paths are dropped


def test_coding_slice_is_limited_to_one_tasks_files_and_relationships():
    state = _state()
    task = next(t for t in state["tasks"] if t.id == "T1")

    context = ContextManager().for_stage(WorkflowStage.CODING, state, "T1")

    assert context["task"]["id"] == "T1"
    assert {f["path"] for f in context["files"]} == set(task.related_files)
    assert AUTH_STORE not in {f["path"] for f in context["files"]}
    assert all(r["source"] in task.related_files and r["target"] in task.related_files
               for r in context["relationships"])
    assert "tasks" not in context and "source_paths" not in context


def test_snapshot_excludes_bulk_paths_but_keeps_understanding():
    snapshot = ContextManager().snapshot(_state())

    understanding = snapshot["repository_understanding"]
    assert "source_paths" not in understanding
    assert understanding["analysis_mode"] == "ai"
    assert len(understanding["relevant_files"]) == 3
