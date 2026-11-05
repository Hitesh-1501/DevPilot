from ai.graph.devpilot_graph import initial_state
from ai.graph.state import (
    STAGE_DEFINITIONS,
    ExecutableTask,
    ExecutionEvent,
    RepositoryUnderstanding,
    StageStatus,
    TaskStatus,
    WorkflowStage,
    WorkflowStatus,
)


def test_stage_definitions_cover_every_stage_once_in_order():
    keys = [stage for stage, _, _ in STAGE_DEFINITIONS]

    assert len(keys) == len(set(keys)) == len(WorkflowStage)
    assert keys.index(WorkflowStage.PLAN_APPROVAL) < keys.index(WorkflowStage.TASK_BREAKDOWN)
    assert keys.index(WorkflowStage.COORDINATOR) < keys.index(WorkflowStage.CODING)
    assert all(label and agent for _, label, agent in STAGE_DEFINITIONS)


def test_status_enums_have_expected_values():
    assert {s.value for s in StageStatus} == {
        "pending", "running", "completed", "blocked", "failed", "cancelled", "skipped",
    }
    assert WorkflowStatus.READY_FOR_EXECUTION.value == "ready_for_execution"
    assert TaskStatus.READY.value == "ready"


def test_execution_event_defaults():
    event = ExecutionEvent(stage="coordinator", agent="Coordinator Agent", status="completed", message="ok")

    assert event.at and event.data == {}


def test_executable_task_defaults_are_safe():
    task = ExecutableTask(
        id="T1", title="t", description="d", type="backend", priority="low",
        estimated_complexity="small", expected_outcome="done",
    )

    assert task.status == TaskStatus.PENDING
    assert task.related_files == [] and task.related_files_verified is False


def test_repository_understanding_defaults_to_heuristic():
    understanding = RepositoryUnderstanding(summary="s")

    assert understanding.analysis_mode == "heuristic"
    assert understanding.relevant_files == [] and understanding.task_files == {}


def test_initial_state_has_empty_reducer_fields():
    state = initial_state(run_id="r")

    assert state["events"] == [] and state["errors"] == [] and state["stage_status"] == {}
    assert state["status"] == "pending" and state["tasks"] == []
