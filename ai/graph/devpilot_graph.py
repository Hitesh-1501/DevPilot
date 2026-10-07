from collections.abc import Hashable
from dataclasses import dataclass, field

from langgraph.graph import END, START, StateGraph

from ai.agents.coding_agent.main import CodingAgent
from ai.agents.coding_agent.validator import PatchValidator
from ai.agents.coordinator.main import CoordinatorAgent
from ai.agents.repository_analyzer.main import RepositoryAnalyzerAgent
from ai.agents.task_breakdown.main import TaskBreakdownAgent
from ai.graph.state import (
    DevPilotState,
    ExecutionEvent,
    StageStatus,
    TaskStatus,
    WorkflowStage,
    WorkflowStatus,
    WorkflowTransitionError,
)
from ai.llm.base import LLMClient
from ai.memory.context_manager import ContextManager
from ai.tools.repository_source import RepositorySource

AGENT_NAMES = {
    WorkflowStage.REPOSITORY_ANALYSIS: "Repository Understanding Agent",
    WorkflowStage.TASK_BREAKDOWN: "Task Breakdown Agent",
    WorkflowStage.COORDINATOR: "Coordinator Agent",
    WorkflowStage.CODING: "Coding Agent",
}

# Stages completed before this run began (done in Weeks 2-3).
CARRIED_STAGES = [
    (WorkflowStage.ISSUE_ANALYSIS, "Issue Analysis Agent", "Issue analysis found for this plan."),
    (WorkflowStage.ENGINEERING_PLAN, "Engineering Plan Agent", "Engineering plan found."),
]


@dataclass
class GraphDependencies:
    source: RepositorySource | None = None  # read-only repository access
    llm_client: LLMClient | None = None  # None = heuristic analysis only
    llm_unavailable_reason: str | None = None
    coordinator: CoordinatorAgent = field(default_factory=CoordinatorAgent)
    analyzer: RepositoryAnalyzerAgent = field(default_factory=RepositoryAnalyzerAgent)
    breakdown: TaskBreakdownAgent = field(default_factory=TaskBreakdownAgent)
    context: ContextManager = field(default_factory=ContextManager)
    coding_agent: CodingAgent = field(default_factory=CodingAgent)
    patch_validator: PatchValidator = field(default_factory=PatchValidator)


def initial_state(**values) -> DevPilotState:
    """Start state with empty reducer fields."""

    return DevPilotState(
        stage_status={},
        events=[],
        errors=[],
        results={},
        tasks=[],
        current_task_id=None,
        handoff={},
        status=WorkflowStatus.PENDING.value,
        **values,  # type: ignore[typeddict-item]
    )


def _event(stage: WorkflowStage, status: str, message: str, **data) -> ExecutionEvent:
    return ExecutionEvent(
        stage=stage.value,
        agent=AGENT_NAMES.get(stage, "Coordinator Agent"),
        status=status,
        message=message,
        data=data,
    )


def _failure(stage: WorkflowStage, error: Exception) -> dict:
    message = str(error) or error.__class__.__name__
    return {
        "status": WorkflowStatus.FAILED.value,
        "current_stage": stage.value,
        "stage_status": {stage.value: StageStatus.FAILED.value},
        "errors": [f"{stage.value}: {message}"],
        "events": [_event(stage, "failed", message)],
    }


def build_devpilot_graph(deps: GraphDependencies):
    coordinator = deps.coordinator

    async def approval_gate(state: DevPilotState) -> dict:
        try:
            coordinator.validate_start(state)
        except WorkflowTransitionError as error:
            return _failure(WorkflowStage.PLAN_APPROVAL, error)

        return {
            "status": WorkflowStatus.RUNNING.value,
            "stage_status": {WorkflowStage.PLAN_APPROVAL.value: StageStatus.COMPLETED.value},
            "events": [
                ExecutionEvent(
                    stage=WorkflowStage.PLAN_APPROVAL.value,
                    agent="Developer",
                    status="completed",
                    message="Plan approved by the developer; execution may start.",
                )
            ],
        }

    async def load_context(state: DevPilotState) -> dict:
        try:
            missing = [key for key in ("repository", "issue", "plan") if key not in state]

            if missing:
                raise ValueError(f"Workflow context is incomplete (missing: {', '.join(missing)}).")

            carried_status = {}
            carried_events = []

            for stage, agent, message in CARRIED_STAGES:
                carried_status[stage.value] = StageStatus.COMPLETED.value
                carried_events.append(
                    ExecutionEvent(stage=stage.value, agent=agent, status="completed", message=message)
                )

            return {"stage_status": carried_status, "events": carried_events}
        except Exception as error:
            return _failure(WorkflowStage.ENGINEERING_PLAN, error)

    async def repository_analysis(state: DevPilotState) -> dict:
        stage = WorkflowStage.REPOSITORY_ANALYSIS
        try:
            coordinator.assert_can_run(stage, state)
            events = [_event(stage, "running", "Reading repository structure.")]

            outcome = await deps.analyzer.understand(
                state["repository"],
                context=deps.context.for_stage(stage, state),
                source=deps.source,
                llm=deps.llm_client,
                unavailable_reason=deps.llm_unavailable_reason,
            )
            understanding = outcome.understanding
            events += [_event(stage, "running", note) for note in outcome.notes]

            if understanding.analysis_mode == "ai":
                message = (
                    f"Repository understanding complete: "
                    f"{len(understanding.relevant_files)} relevant file(s) verified by AI."
                )
            else:
                message = "Repository structure analysed without AI file inspection."
                if understanding.fallback_reason:
                    message += f" {understanding.fallback_reason}"

            events.append(
                _event(
                    stage,
                    "completed",
                    message,
                    mode=understanding.analysis_mode,
                    files_read=understanding.files_read,
                    relevant_files=len(understanding.relevant_files),
                )
            )

            return {
                "current_stage": stage.value,
                "repository_understanding": understanding,
                "stage_status": {stage.value: StageStatus.COMPLETED.value},
                "events": events,
            }
        except Exception as error:
            return _failure(stage, error)

    async def task_breakdown(state: DevPilotState) -> dict:
        stage = WorkflowStage.TASK_BREAKDOWN
        try:
            coordinator.assert_can_run(stage, state)
            context = deps.context.for_stage(stage, state)
            tasks = deps.breakdown.break_down(
                state["plan"], state.get("analysis"), state.get("repository_understanding")
            )
            return {
                "current_stage": stage.value,
                "tasks": tasks,
                "stage_status": {stage.value: StageStatus.COMPLETED.value},
                "events": [
                    _event(stage, "running", "Converting the approved plan into tasks.", plan_tasks=len(context["tasks"])),
                    _event(stage, "completed", f"{len(tasks)} executable task(s) prepared.", tasks=len(tasks)),
                ],
            }
        except Exception as error:
            return _failure(stage, error)

    async def coordinator_node(state: DevPilotState) -> dict:
        stage = WorkflowStage.COORDINATOR
        try:
            coordinator.assert_can_run(stage, state)
            dispatch = coordinator.dispatch(state)
            handoff = {"next_task": dispatch["task_id"], "agent": dispatch["agent"], "context": dispatch["context"]}
            return {
                "current_stage": stage.value,
                "current_task_id": dispatch["task_id"],
                "handoff": handoff,
                "status": WorkflowStatus.READY_FOR_EXECUTION.value,
                "stage_status": {stage.value: StageStatus.COMPLETED.value},
                "results": {"dispatch": {"task_id": dispatch["task_id"], "agent": dispatch["agent"]}},
                "events": [
                    _event(
                        stage,
                        "completed",
                        f"Task {dispatch['task_id']} is ready for the {dispatch['agent'].replace('_', ' ')}.",
                        task_id=dispatch["task_id"],
                    )
                ],
            }
        except Exception as error:
            return _failure(stage, error)

    async def coding_node(state: DevPilotState) -> dict:
        stage = WorkflowStage.CODING
        task_id = state.get("current_task_id")
        tasks = list(state.get("tasks", []))
        task_idx = next((i for i, t in enumerate(tasks) if t.id == task_id), None)

        if task_idx is None:
            return _failure(stage, ValueError(f"Task '{task_id}' not found for Coding Agent."))

        target_task = tasks[task_idx]
        events = [
            _event(
                stage,
                "running",
                f"Coding Agent started generating code for task {task_id}: {target_task.title}",
                task_id=task_id,
            )
        ]

        try:
            task_context = deps.context.for_stage(stage, state, task_id)
            code_change = await deps.coding_agent.generate_code_change(task_context)

            val_result = deps.patch_validator.validate_code_change(
                code_change,
                allowed_files=target_task.related_files,
                task_authorized_files=target_task.related_files,
            )

            if not val_result.is_valid:
                error_msg = f"Patch validation failed for task {task_id}: {'; '.join(val_result.errors)}"
                events.append(_event(stage, "failed", error_msg, task_id=task_id, errors=val_result.errors))
                target_task.status = TaskStatus.FAILED
                tasks[task_idx] = target_task
                return {
                    "current_stage": stage.value,
                    "stage_status": {stage.value: StageStatus.FAILED.value},
                    "tasks": tasks,
                    "errors": [f"{stage.value}: {error_msg}"],
                    "events": events,
                }

            events.append(
                _event(
                    stage,
                    "completed",
                    f"Coding Agent successfully generated and validated code changes for task {task_id} ({len(code_change.files)} file(s) modified).",
                    task_id=task_id,
                    files=[f.path for f in code_change.files],
                    summary=code_change.summary,
                )
            )

            target_task.status = TaskStatus.COMPLETED
            tasks[task_idx] = target_task

            return {
                "current_stage": stage.value,
                "stage_status": {stage.value: StageStatus.COMPLETED.value},
                "tasks": tasks,
                "results": {"code_changes": {task_id: code_change.model_dump(mode="json")}},
                "events": events,
            }
        except Exception as error:
            return _failure(stage, error)

    def route(state: DevPilotState) -> str:
        if state.get("errors"):
            return END

        if state.get("current_stage") == WorkflowStage.COORDINATOR.value and not state.get("execute_coding"):
            return END

        if state.get("current_stage") == WorkflowStage.CODING.value:
            return END

        stage = coordinator.next_stage(state)
        if stage == WorkflowStage.CODING and not state.get("execute_coding"):
            return END

        return stage.value if stage else END


    targets: dict[Hashable, str] = {
        WorkflowStage.REPOSITORY_ANALYSIS.value: WorkflowStage.REPOSITORY_ANALYSIS.value,
        WorkflowStage.TASK_BREAKDOWN.value: WorkflowStage.TASK_BREAKDOWN.value,
        WorkflowStage.COORDINATOR.value: WorkflowStage.COORDINATOR.value,
        WorkflowStage.CODING.value: WorkflowStage.CODING.value,
        END: END,
    }

    def gate_route(state: DevPilotState) -> str:
        return END if state.get("errors") else "load_context"

    graph = StateGraph(DevPilotState)
    graph.add_node("approval_gate", approval_gate)
    graph.add_node("load_context", load_context)
    graph.add_node(WorkflowStage.REPOSITORY_ANALYSIS.value, repository_analysis)
    graph.add_node(WorkflowStage.TASK_BREAKDOWN.value, task_breakdown)
    graph.add_node(WorkflowStage.COORDINATOR.value, coordinator_node)
    graph.add_node(WorkflowStage.CODING.value, coding_node)

    graph.add_edge(START, "approval_gate")
    graph.add_conditional_edges(
        "approval_gate", gate_route, {"load_context": "load_context", END: END}
    )

    for node in (
        "load_context",
        WorkflowStage.REPOSITORY_ANALYSIS.value,
        WorkflowStage.TASK_BREAKDOWN.value,
        WorkflowStage.COORDINATOR.value,
        WorkflowStage.CODING.value,
    ):
        graph.add_conditional_edges(node, route, targets)

    return graph.compile()

