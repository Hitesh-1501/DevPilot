"""Deterministic, evidence-linked workflow reporting.

This agent does not call an LLM. It renders only persisted facts supplied by
the application service and labels unavailable evidence explicitly.
"""

from __future__ import annotations

from typing import Any


class ReportingAgent:
    schema_version = 2

    def render(self, evidence: dict[str, Any]) -> dict[str, Any]:
        tasks = evidence.get("tasks") or []
        post_change = evidence.get("post_change") or {}
        testing = post_change.get("testing") or {}
        review = post_change.get("review") or {}
        publication = evidence.get("publication") or {}
        completed = sum(task.get("status") == "completed" for task in tasks)
        failed = sum(task.get("status") == "failed" for task in tasks)
        proposal_tasks = [task for task in tasks if task.get("code_change")]
        paths = sorted({
            str(item.get("path"))
            for task in proposal_tasks
            for item in (task.get("code_change") or {}).get("files", [])
            if item.get("path")
        })
        pending_steps: list[str] = []
        if evidence.get("coding_status") != "completed":
            pending_steps.append("Complete all approved workflow tasks.")
        if evidence.get("downstream_status") not in {"completed", "failed", "cancelled"}:
            pending_steps.append("Complete downstream validation.")
        if evidence.get("publication_status") != "pr_created":
            pending_steps.append("Publication still requires its separate human-controlled workflow.")

        return {
            "schema_version": self.schema_version,
            "workflow_id": evidence["workflow_id"],
            "repository_id": evidence["repository_id"],
            "issue": evidence.get("issue") or {},
            "source": evidence.get("source") or {},
            "outcome": evidence["outcome"],
            "milestones": {
                "phase": evidence.get("phase"),
                "coding": evidence.get("coding_status"),
                "downstream": evidence.get("downstream_status"),
                "publication": evidence.get("publication_status"),
            },
            "task_summary": {
                "total": len(tasks), "completed": completed, "failed": failed,
                "proposal_tasks": len(proposal_tasks),
            },
            "coding": {"changed_files": paths, "proposal_count": len(proposal_tasks)},
            "impact": post_change.get("impact"),
            "testing": {
                "status": testing.get("status", "not_run"),
                "summary": testing.get("summary", "No saved Testing Agent result."),
                "regression_status": testing.get("regression_status", "not_run"),
                "executed_command_count": len(testing.get("commands") or []),
                "limitations": testing.get("limitations") or [],
            },
            "review": {
                "status": "completed" if post_change.get("review") else (
                    "failed" if post_change.get("failed_stage") == "review" else "not_started"
                ),
                "summary": review.get("summary"),
                "finding_count": len(review.get("findings") or []),
            },
            "publication": {
                "status": publication.get("status", evidence.get("publication_status") or "pending"),
                "pr_number": publication.get("pr_number"), "pr_url": publication.get("pr_url"),
            },
            "human_review": evidence.get("human_review"),
            "documentation": evidence.get("documentation"),
            "errors": evidence.get("errors") or [],
            "pending_steps": pending_steps,
            "provenance": evidence.get("provenance") or [],
        }
