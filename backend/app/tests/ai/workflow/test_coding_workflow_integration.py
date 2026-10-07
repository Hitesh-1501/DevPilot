import pytest

from ai.agents.coding_agent import (
    CodingAgent,
    CodeChangeResult,
    FileAction,
    FileModification,
    PatchValidator,
)
from ai.graph.devpilot_graph import (
    GraphDependencies,
    build_devpilot_graph,
    initial_state,
)
from ai.graph.state import (
    DevPilotState,
    ExecutableTask,
    RepositoryUnderstanding,
    StageStatus,
    TaskStatus,
    WorkflowStage,
    WorkflowStatus,
)
from ai.llm.mock_client import MockLLMClient
from ai.memory.context_manager import ContextManager
from ai.context.issue_context import RepositoryContext
from ai.agents.repository_analyzer.schemas import RelevantFile, FileRelevance


from ai.agents.engineering_planner.schemas import EngineeringPlanResult, EngineeringTask, TaskType, TaskPriority, TaskComplexity

def _create_ready_state(task_id: str = "T1") -> DevPilotState:
    return DevPilotState(
        repository=RepositoryContext(
            owner="octocat",
            name="Hello-World",
            full_name="octocat/Hello-World",
            language="Python",
            default_branch="main",
            description="Testing repo",
        ),
        issue={"number": 1, "title": "Add helper"},
        plan=EngineeringPlanResult(
            summary="Test plan",
            approach="Implement helper in src/example.py",
            tasks=[
                EngineeringTask(
                    id=task_id,
                    title="Implement helper function",
                    description="Write helper in src/example.py",
                    type=TaskType.BACKEND,
                    priority=TaskPriority.HIGH,
                    estimated_complexity=TaskComplexity.SMALL,
                    dependencies=[],
                )
            ],
            testing_strategy=["Unit test"],
        ),
        plan_status="completed",
        approval_status="approved",
        repository_understanding=RepositoryUnderstanding(
            summary="Test repo",
            relevant_files=[
                RelevantFile(
                    path="src/example.py",
                    relevance=FileRelevance.HIGH,
                    role="Helper logic",
                    reason="Target file",
                    confidence=0.9,
                )
            ],
        ),
        tasks=[
            ExecutableTask(
                id=task_id,
                title="Implement helper function",
                description="Write helper in src/example.py",
                type="feature",
                priority="high",
                estimated_complexity="low",
                related_files=["src/example.py"],
                expected_outcome="Helper function exists",
                status=TaskStatus.READY,
                order=1,
            )
        ],
        current_task_id=task_id,
        stage_status={
            WorkflowStage.REPOSITORY_ANALYSIS.value: StageStatus.COMPLETED.value,
            WorkflowStage.TASK_BREAKDOWN.value: StageStatus.COMPLETED.value,
            WorkflowStage.COORDINATOR.value: StageStatus.COMPLETED.value,
        },
        file_contents={"src/example.py": "# original\n"},
    )


@pytest.mark.asyncio
async def test_coding_workflow_graph_executes_coding_stage():
    deps = GraphDependencies(
        llm_client=MockLLMClient(),
        coding_agent=CodingAgent(MockLLMClient()),
        patch_validator=PatchValidator(),
        context=ContextManager(),
    )
    graph = build_devpilot_graph(deps)

    state = _create_ready_state("T1")
    # Tell router to execute coding stage
    state["execute_coding"] = True
    state["current_stage"] = WorkflowStage.COORDINATOR.value

    final = await graph.ainvoke(state)

    assert final["stage_status"][WorkflowStage.CODING.value] == StageStatus.COMPLETED.value
    assert final["tasks"][0].status == TaskStatus.COMPLETED
    assert "code_changes" in final.get("results", {})
    assert "T1" in final["results"]["code_changes"]

    # Verify event logged
    coding_events = [e for e in final["events"] if e.stage == WorkflowStage.CODING.value]
    assert len(coding_events) >= 1
    assert any("Coding Agent successfully" in e.message for e in coding_events)


@pytest.mark.asyncio
async def test_coding_workflow_handles_patch_validation_failure():
    class FailingCodingAgent:
        model_name = "mock-failing"

        async def generate_code_change(self, context):
            return CodeChangeResult(
                task_id=context["task"]["id"],
                summary="Attempted illegal modification",
                files=[
                    FileModification(
                        path="../outside.py",
                        action=FileAction.MODIFY,
                        explanation="Path traversal attempt",
                        new_content="print('hacked')",
                    )
                ],
            )

    deps = GraphDependencies(
        llm_client=MockLLMClient(),
        coding_agent=FailingCodingAgent(),
        patch_validator=PatchValidator(),
        context=ContextManager(),
    )
    graph = build_devpilot_graph(deps)

    state = _create_ready_state("T1")
    state["execute_coding"] = True
    state["current_stage"] = WorkflowStage.COORDINATOR.value

    final = await graph.ainvoke(state)

    assert final["stage_status"][WorkflowStage.CODING.value] == StageStatus.FAILED.value
    assert final["tasks"][0].status == TaskStatus.FAILED
    assert any("Path traversal detected" in err for err in final["errors"])
