from ai.reporting.main import ReportingAgent


def test_reporting_agent_preserves_not_run_failure_and_pending_truthfully():
    artifact = ReportingAgent().render({
        "workflow_id": "run-1", "repository_id": "repo-1", "outcome": "validation_failed",
        "phase": "downstream", "coding_status": "completed", "downstream_status": "failed",
        "publication_status": "pending", "tasks": [{"status": "completed", "code_change": {
            "files": [{"path": "src/app.py"}]
        }}],
        "post_change": {"status": "failed", "failed_stage": "review", "testing": {
            "status": "not_run", "summary": "No disposable runner.", "commands": [],
            "regression_status": "not_run",
        }},
        "errors": ["Review failed safely."], "provenance": [{"kind": "workflow_run", "id": "run-1"}],
    })

    assert artifact["testing"]["status"] == "not_run"
    assert artifact["schema_version"] == 2
    assert artifact["human_review"] is None
    assert artifact["documentation"] is None
    assert artifact["testing"]["executed_command_count"] == 0
    assert artifact["review"]["status"] == "failed"
    assert artifact["outcome"] == "validation_failed"
    assert artifact["pending_steps"] == ["Publication still requires its separate human-controlled workflow."]
