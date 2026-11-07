from datetime import datetime, timezone

from app.services.application_service import (
    _is_failed_report_run,
    _is_successful_report_run,
    _is_terminal_report_run,
)


def _row(*, status="completed", task_status="completed", post_change="completed", code=True):
    now = datetime.now(timezone.utc)
    task = {"status": task_status}
    if code:
        task["code_change"] = {"files": [{"path": "src/Main.kt"}]}
    return (status, "review", [task], {"post_change": {"status": post_change}}, now, now, now)


def test_report_success_requires_completed_tasks_code_and_post_change_validation():
    assert _is_successful_report_run(_row()) is True
    assert _is_successful_report_run(_row(status="awaiting_publication")) is False
    assert _is_successful_report_run(_row(post_change="failed")) is False
    assert _is_successful_report_run(_row(task_status="failed")) is False
    assert _is_successful_report_run(_row(code=False)) is False


def test_report_failure_includes_run_task_and_post_change_failures_but_not_cancellation():
    assert _is_failed_report_run(_row(status="failed")) is True
    assert _is_failed_report_run(_row(task_status="failed")) is True
    assert _is_failed_report_run(_row(post_change="failed")) is True
    assert _is_failed_report_run(_row(status="cancelled")) is False


def test_report_terminal_denominator_includes_validation_failure_not_pending_milestones():
    assert _is_terminal_report_run(_row(status="completed")) is True
    assert _is_terminal_report_run(_row(status="failed")) is True
    assert _is_terminal_report_run(_row(status="cancelled")) is True
    assert _is_terminal_report_run(_row(status="validation_failed")) is True
    assert _is_terminal_report_run(_row(status="coding_complete")) is False
    assert _is_terminal_report_run(_row(status="awaiting_publication")) is False
