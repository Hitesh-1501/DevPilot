"""Coordinator Agent: decides what runs next. Contains no agent logic."""

from typing import Any

from ai.graph.state import (
    EXECUTED_STAGES,
    DevPilotState,
    StageStatus,
    TaskStatus,
    WorkflowStage,
    WorkflowTransitionError,
)
from ai.memory.context_manager import ContextManager
from ai.agents.task_breakdown.execution import execution_method


class CoordinatorAgent:
    def __init__(self, context_manager: ContextManager | None = None) -> None:
        self.context = context_manager or ContextManager()

    def validate_start(self, state: DevPilotState) -> None:
        """Only a completed, human-approved plan may start execution."""

        if state.get("plan_status") != "completed" or "plan" not in state:
            raise WorkflowTransitionError("The engineering plan is not completed.")

        if state.get("approval_status") != "approved":
            raise WorkflowTransitionError(
                "The engineering plan must be approved before execution can start."
            )

        if not state["plan"].tasks:
            raise WorkflowTransitionError("The approved plan has no tasks.")

    def next_stage(self, state: DevPilotState) -> WorkflowStage | None:
        done = state.get("stage_status", {})

        for stage in EXECUTED_STAGES:
            if done.get(stage.value) != StageStatus.COMPLETED.value:
                return stage

        return None

    def assert_can_run(self, stage: WorkflowStage, state: DevPilotState) -> None:
        """Stops a stage from running before the stages ahead of it."""

        for earlier in EXECUTED_STAGES:
            if earlier == stage:
                return

            if state.get("stage_status", {}).get(earlier.value) != StageStatus.COMPLETED.value:
                raise WorkflowTransitionError(
                    f"'{stage.value}' cannot run before '{earlier.value}' is completed."
                )

    def dispatch(self, state: DevPilotState) -> dict[str, Any]:
        """Pick the next ready task and prepare its context for the agent."""

        ready = sorted(
            (t for t in state.get("tasks", []) if t.status == TaskStatus.READY
             and execution_method(t.model_dump(mode="json")) in {"coding_agent", "repository_inspection"}),
            key=lambda t: t.order,
        )

        if not ready:
            raise WorkflowTransitionError("No task is ready to execute.")

        task = ready[0]
        return {
            "task_id": task.id,
            "agent": task.agent,
            "context": self.context.for_stage(WorkflowStage.CODING, state, task.id),
        }
