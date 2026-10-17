import pytest

from ai.agents.coordinator.main import CoordinatorAgent
from ai.agents.engineering_planner.validation import EngineeringPlanValidationError
from ai.agents.engineering_planner.schemas import PlanReviewDetails
from ai.agents.repository_analyzer.main import RepositoryAnalyzerAgent
from ai.agents.task_breakdown.main import TaskBreakdownAgent
from ai.graph.state import RepositoryUnderstanding, WorkflowStage, WorkflowTransitionError
from app.tests.ai.workflow.helpers import (
    AUTH_FORM, AUTH_SERVICE, AUTH_STORE, LOGIN_SCREEN, PATHS, REPOSITORY,
    good_analysis, make_analysis, make_plan, make_state, task,
)
from ai.agents.repository_analyzer.schemas import FileRelevance, RelevantFile


def _verified_understanding(task_files=None):
    return RepositoryUnderstanding(
        summary="s",
        analysis_mode="ai",
        relevant_files=[
            RelevantFile(path=AUTH_FORM, relevance="high", role="Password submission form", reason="handles login password", confidence=0.9),
            RelevantFile(path=AUTH_SERVICE, relevance="medium", role="Auth request service", reason="sends login", confidence=0.7),
            RelevantFile(path=LOGIN_SCREEN, relevance="low", role="Login screen", reason="renders form", confidence=0.5),
        ],
        task_files=task_files or {},
        source_paths=PATHS,
    )


def test_analyzer_ignores_noise_and_finds_key_files():
    understanding = RepositoryAnalyzerAgent().analyze(REPOSITORY, PATHS)

    assert all("node_modules" not in p for p in understanding.source_paths)
    assert "README.md" in understanding.key_files
    assert "package.json" in understanding.key_files
    assert understanding.languages["TypeScript"] >= 1
    assert "Node.js" in understanding.frameworks
    assert understanding.analysis_mode == "heuristic"


def test_analyzer_fallback_is_marked_degraded_with_reason():
    fallback = RepositoryAnalyzerAgent().fallback(REPOSITORY, "tree unavailable")

    assert fallback.degraded is True and fallback.fallback_reason == "tree unavailable"


def test_task_breakdown_orders_by_dependency_then_priority():
    plan = make_plan(
        [
            task("T1", priority="low"),
            task("T2", priority="critical", deps=["T1"]),
            task("T3", priority="high"),
        ]
    )

    tasks = TaskBreakdownAgent().break_down(plan)

    assert [t.id for t in tasks] == ["T3", "T1", "T2"]
    assert [t.status.value for t in tasks] == ["ready", "ready", "pending"]
    assert [t.order for t in tasks] == [1, 2, 3]


def test_every_plan_task_maps_to_exactly_one_executable_task():
    plan = make_plan()

    tasks = TaskBreakdownAgent().break_down(plan, make_analysis(), _verified_understanding())

    assert sorted(t.id for t in tasks) == sorted(t.id for t in plan.tasks)
    assert len({t.id for t in tasks}) == len(plan.tasks)
    by_id = {t.id: t for t in tasks}
    for original in plan.tasks:
        assert by_id[original.id].title == original.title
        assert by_id[original.id].dependencies == list(original.dependencies)


def test_dependency_cycles_are_rejected():
    cyclic = make_plan([task("T1", deps=["T2"]), task("T2", deps=["T1"])])

    with pytest.raises(EngineeringPlanValidationError):
        TaskBreakdownAgent().break_down(cyclic)


def test_plan_tasks_are_all_executable_repository_changes():
    tasks = {t.id: t for t in TaskBreakdownAgent().break_down(make_plan())}

    assert tasks["T1"].agent == "coding_agent"
    assert tasks["T3"].agent == "coding_agent"
    assert tasks["T1"].expected_outcome


def test_related_files_prefer_the_ai_task_file_map():
    understanding = _verified_understanding({"T1": [AUTH_SERVICE, AUTH_STORE]})

    tasks = {t.id: t for t in TaskBreakdownAgent().break_down(make_plan(), make_analysis(), understanding)}

    assert tasks["T1"].related_files == [AUTH_SERVICE, AUTH_STORE]
    assert tasks["T1"].related_files_verified is True


def test_related_files_fall_back_to_scoring_verified_files():
    tasks = {t.id: t for t in TaskBreakdownAgent().break_down(make_plan(), make_analysis(), _verified_understanding())}

    # T1 "Fix password handling in AuthForm": the AuthForm file must rank first.
    assert tasks["T1"].related_files[0] == AUTH_FORM
    assert tasks["T1"].related_files_verified is True
    assert set(tasks["T1"].related_files) <= {AUTH_FORM, AUTH_SERVICE, LOGIN_SCREEN}


def test_related_files_use_path_heuristic_only_without_verified_files():
    heuristic = RepositoryAnalyzerAgent().analyze(REPOSITORY, PATHS)

    tasks = {t.id: t for t in TaskBreakdownAgent().break_down(make_plan(), make_analysis(), heuristic)}

    assert tasks["T1"].related_files_verified is False
    assert any("AuthForm" in f for f in tasks["T1"].related_files)

    no_understanding = TaskBreakdownAgent().break_down(make_plan())
    assert all(t.related_files == [] and not t.related_files_verified for t in no_understanding)


def test_single_task_carries_human_approved_new_file_scope():
    plan = make_plan([task("T1", title="Create devpilot-publication-smoke.md")])
    plan.review_details = PlanReviewDetails.model_validate({
        "business_impact": "Confirm the publication workflow.",
        "implementation_risk": "low",
        "risk_rationale": "One harmless Markdown file.",
        "rollback_plan": "Discard the proposal.",
        "required_files": [{
            "path": "devpilot-publication-smoke.md",
            "action": "create",
            "rationale": "Exact human-approved smoke marker.",
        }],
        "estimated_effort": "Small unmeasured change.",
    })
    understanding = _verified_understanding()

    result = TaskBreakdownAgent().break_down(plan, make_analysis(), understanding)[0]

    assert result.authorized_create_files == ["devpilot-publication-smoke.md"]
    assert "devpilot-publication-smoke.md" in result.related_files


def test_task_preserves_twelve_approved_verified_files_and_rejects_larger_scope():
    paths = [f"src/feature/File{index}.kt" for index in range(12)]
    plan = make_plan([task("T1", title="Update the approved Kotlin feature files")])
    plan.tasks[0].proposed_files = paths
    plan.review_details = PlanReviewDetails.model_validate({
        "business_impact": "Apply one bounded feature correction.",
        "implementation_risk": "medium",
        "risk_rationale": "Multiple related Kotlin files are involved.",
        "rollback_plan": "Discard the saved proposal.",
        "required_files": [
            {"path": path, "action": "modify", "rationale": "Approved feature scope."}
            for path in paths
        ],
        "estimated_effort": "Bounded multi-file change.",
    })
    understanding = RepositoryUnderstanding(
        summary="Feature",
        analysis_mode="ai",
        relevant_files=[
            RelevantFile(path=path, relevance="high", role="Feature source", reason="Approved task", confidence=.9)
            for path in paths
        ],
        source_paths=paths,
    )

    result = TaskBreakdownAgent().break_down(plan, make_analysis(), understanding)[0]

    assert result.related_files == paths
    assert result.related_files_verified is True

    extra = "src/feature/File12.kt"
    plan.tasks[0].proposed_files.append(extra)
    plan.review_details.required_files.append(
        type(plan.review_details.required_files[0]).model_validate(
            {"path": extra, "action": "modify", "rationale": "Exceeds the bounded task scope."}
        )
    )
    with pytest.raises(ValueError, match="bounded Coding Agent limit is 12"):
        TaskBreakdownAgent().break_down(plan, make_analysis(), understanding)


def test_unverified_actionless_candidate_does_not_authorize_file_creation():
    plan = make_plan([task("T1", title="Prepare a repository marker")])
    plan.tasks[0].proposed_files = ["unverified-marker.md"]
    plan.review_details = PlanReviewDetails.model_validate({
        "business_impact": "Record a proposed file candidate.",
        "implementation_risk": "low",
        "risk_rationale": "The candidate still requires repository verification.",
        "rollback_plan": "Discard the proposal.",
        "required_files": [{
            "path": "unverified-marker.md",
            "rationale": "AI-proposed path without a recorded create action.",
        }],
        "estimated_effort": "Small unmeasured change.",
    })

    result = TaskBreakdownAgent().break_down(
        plan,
        make_analysis(),
        _verified_understanding(),
    )[0]

    assert result.authorized_create_files == []
    assert result.related_files == ["unverified-marker.md"]
    assert result.related_files_verified is False


def test_coordinator_blocks_unapproved_and_out_of_order():
    coordinator = CoordinatorAgent()

    with pytest.raises(WorkflowTransitionError):
        coordinator.validate_start(make_state(approval="rejected"))

    with pytest.raises(WorkflowTransitionError):
        coordinator.assert_can_run(WorkflowStage.COORDINATOR, make_state())

    assert coordinator.next_stage(make_state()) == WorkflowStage.REPOSITORY_ANALYSIS
