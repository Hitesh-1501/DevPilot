import pytest

from ai.graph.state import StageStatus, WorkflowStage, WorkflowTransitionError
from ai.graph.transitions import cancel_open_stages, transition_stage


def test_transition_contract_supports_retry_and_replay():
    saved = transition_stage({}, WorkflowStage.REVIEW, StageStatus.RUNNING)
    saved = transition_stage(saved, WorkflowStage.REVIEW, StageStatus.FAILED)
    saved = transition_stage(saved, WorkflowStage.REVIEW, StageStatus.FAILED)
    saved = transition_stage(saved, WorkflowStage.REVIEW, StageStatus.RUNNING)
    saved = transition_stage(saved, WorkflowStage.REVIEW, StageStatus.COMPLETED)
    assert saved["review"] == "completed"


def test_transition_contract_rejects_terminal_reversal():
    saved = transition_stage({}, WorkflowStage.CODING, StageStatus.COMPLETED)
    with pytest.raises(WorkflowTransitionError, match="completed to running"):
        transition_stage(saved, WorkflowStage.CODING, StageStatus.RUNNING)


def test_cancellation_marks_only_open_current_stage():
    saved = {"coding": "completed", "impact_analysis": "running", "testing": "pending"}
    result = cancel_open_stages(saved, "impact_analysis")
    assert result == {"coding": "completed", "impact_analysis": "cancelled", "testing": "pending"}
