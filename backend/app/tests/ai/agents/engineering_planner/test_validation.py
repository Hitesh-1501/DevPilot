import pytest

from ai.agents.engineering_planner.schemas import (
    EngineeringPlanResult,
    EngineeringTask,
    TaskComplexity,
    TaskPriority,
    TaskType,
)
from ai.agents.engineering_planner.validation import (
    EngineeringPlanValidationError,
    validate_engineering_plan,
)


def _task(id_, deps=None) -> EngineeringTask:
    return EngineeringTask(
        id=id_,
        title=f"Task {id_}",
        description="Do the thing.",
        type=TaskType.BACKEND,
        priority=TaskPriority.MEDIUM,
        dependencies=deps or [],
        estimated_complexity=TaskComplexity.MEDIUM,
    )


def _plan(tasks) -> EngineeringPlanResult:
    return EngineeringPlanResult(
        summary="Summary",
        approach="Approach",
        tasks=tasks,
        testing_strategy=["Run the test suite."],
    )


def test_valid_plan_with_no_dependencies_passes():
    plan = _plan([_task("T1"), _task("T2"), _task("T3")])
    validate_engineering_plan(plan)  # should not raise


def test_valid_plan_with_a_linear_dependency_chain_passes():
    plan = _plan([
        _task("T1"),
        _task("T2", deps=["T1"]),
        _task("T3", deps=["T2"]),
    ])
    validate_engineering_plan(plan)  # should not raise


def test_valid_plan_with_a_diamond_dependency_passes():
    plan = _plan([
        _task("T1"),
        _task("T2", deps=["T1"]),
        _task("T3", deps=["T1"]),
        _task("T4", deps=["T2", "T3"]),
    ])
    validate_engineering_plan(plan)  # should not raise


def test_empty_task_list_is_rejected():
    plan = _plan([])

    with pytest.raises(
        EngineeringPlanValidationError,
        match="at least one task",
    ):
        validate_engineering_plan(plan)


def test_duplicate_task_ids_are_rejected():
    plan = _plan([_task("T1"), _task("T1")])

    with pytest.raises(
        EngineeringPlanValidationError,
        match="Duplicate task IDs",
    ):
        validate_engineering_plan(plan)


def test_duplicate_ids_reports_all_duplicates_not_just_first():
    plan = _plan([_task("T1"), _task("T1"), _task("T2"), _task("T2")])

    with pytest.raises(EngineeringPlanValidationError) as exc_info:
        validate_engineering_plan(plan)

    message = str(exc_info.value)
    assert "T1" in message
    assert "T2" in message


def test_dependency_on_unknown_task_is_rejected():
    plan = _plan([_task("T1", deps=["T99"])])

    with pytest.raises(
        EngineeringPlanValidationError,
        match="unknown task 'T99'",
    ):
        validate_engineering_plan(plan)


def test_self_dependency_is_rejected():
    plan = _plan([_task("T1", deps=["T1"])])

    with pytest.raises(
        EngineeringPlanValidationError,
        match="lists itself as a dependency",
    ):
        validate_engineering_plan(plan)


def test_direct_two_task_cycle_is_rejected():
    plan = _plan([
        _task("T1", deps=["T2"]),
        _task("T2", deps=["T1"]),
    ])

    with pytest.raises(
        EngineeringPlanValidationError,
        match="Circular dependency",
    ) as exc_info:
        validate_engineering_plan(plan)

    message = str(exc_info.value)
    assert "T1" in message
    assert "T2" in message


def test_longer_cycle_is_rejected():
    plan = _plan([
        _task("T1", deps=["T3"]),
        _task("T2", deps=["T1"]),
        _task("T3", deps=["T2"]),
    ])

    with pytest.raises(
        EngineeringPlanValidationError,
        match="Circular dependency",
    ):
        validate_engineering_plan(plan)


def test_cycle_alongside_valid_tasks_only_flags_the_cycle():
    plan = _plan([
        _task("T1"),
        _task("T2", deps=["T1"]),
        _task("T3", deps=["T4"]),
        _task("T4", deps=["T3"]),
    ])

    with pytest.raises(EngineeringPlanValidationError) as exc_info:
        validate_engineering_plan(plan)

    message = str(exc_info.value)
    assert "T3" in message
    assert "T4" in message
    # T1/T2 form a valid chain and shouldn't be reported as part of
    # the cycle.
    assert "Circular dependency detected among tasks: T3, T4" in message


def test_multiple_kinds_of_errors_are_all_reported_together():
    plan = _plan([
        _task("T1", deps=["T1"]),  # self-dependency
        _task("T1"),  # duplicate id
        _task("T2", deps=["T99"]),  # unknown dependency
    ])

    with pytest.raises(EngineeringPlanValidationError) as exc_info:
        validate_engineering_plan(plan)

    message = str(exc_info.value)
    assert "Duplicate task IDs" in message
    assert "lists itself as a dependency" in message
    assert "unknown task 'T99'" in message
