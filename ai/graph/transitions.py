"""Deterministic persisted stage transition contract.

LangGraph prepares the pre-coding stages while backend services own coding,
validation and publication. Both paths use this module so status changes are
validated in one place; authorization and human approvals remain service/API
responsibilities and are never delegated to the graph or an LLM.
"""

from __future__ import annotations

from collections.abc import Mapping

from ai.graph.state import StageStatus, WorkflowStage, WorkflowTransitionError


STAGE_ORDER = tuple(stage.value for stage in WorkflowStage)
TERMINAL_STAGE_STATES = {
    StageStatus.COMPLETED.value,
    StageStatus.CANCELLED.value,
    StageStatus.SKIPPED.value,
}
RETRYABLE_STAGE_STATES = {
    StageStatus.FAILED.value,
    StageStatus.BLOCKED.value,
}

_ALLOWED: dict[str, set[str]] = {
    StageStatus.PENDING.value: {
        StageStatus.PENDING.value,
        StageStatus.RUNNING.value,
        StageStatus.COMPLETED.value,
        StageStatus.BLOCKED.value,
        StageStatus.FAILED.value,
        StageStatus.CANCELLED.value,
        StageStatus.SKIPPED.value,
    },
    StageStatus.RUNNING.value: {
        StageStatus.RUNNING.value,
        StageStatus.COMPLETED.value,
        StageStatus.BLOCKED.value,
        StageStatus.FAILED.value,
        StageStatus.CANCELLED.value,
        StageStatus.SKIPPED.value,
    },
    StageStatus.BLOCKED.value: {
        StageStatus.BLOCKED.value,
        StageStatus.RUNNING.value,
        StageStatus.CANCELLED.value,
    },
    StageStatus.FAILED.value: {
        StageStatus.FAILED.value,
        StageStatus.RUNNING.value,
        StageStatus.CANCELLED.value,
    },
    StageStatus.COMPLETED.value: {StageStatus.COMPLETED.value},
    StageStatus.CANCELLED.value: {StageStatus.CANCELLED.value},
    StageStatus.SKIPPED.value: {
        StageStatus.SKIPPED.value,
        StageStatus.RUNNING.value,
        StageStatus.CANCELLED.value,
    },
}


def transition_stage(
    saved: Mapping[str, str] | None,
    stage: WorkflowStage | str,
    outcome: StageStatus | str,
) -> dict[str, str]:
    """Return a new stage map after validating one replay-safe transition."""

    stage_key = stage.value if isinstance(stage, WorkflowStage) else stage
    next_value = outcome.value if isinstance(outcome, StageStatus) else outcome
    if stage_key not in STAGE_ORDER:
        raise WorkflowTransitionError(f"Unsupported workflow stage: {stage_key}.")
    if next_value not in _ALLOWED:
        raise WorkflowTransitionError(f"Unsupported stage outcome: {next_value}.")
    result = dict(saved or {})
    current = result.get(stage_key, StageStatus.PENDING.value)
    if next_value not in _ALLOWED.get(current, set()):
        raise WorkflowTransitionError(
            f"Invalid {stage_key} transition from {current} to {next_value}."
        )
    result[stage_key] = next_value
    return result


def cancel_open_stages(saved: Mapping[str, str] | None, current_stage: str | None) -> dict[str, str]:
    """Persist cancellation on the active stage without fabricating later work."""

    result = dict(saved or {})
    if current_stage in STAGE_ORDER:
        current = result.get(current_stage, StageStatus.PENDING.value)
        if current not in TERMINAL_STAGE_STATES:
            result = transition_stage(result, current_stage, StageStatus.CANCELLED)
    return result
