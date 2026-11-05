from __future__ import annotations

from datetime import datetime
from typing import Any

from app.models.workflow import WorkflowRun

CODING_COMPLETE = "coding_complete"
VALIDATION_FAILED = "validation_failed"
AWAITING_PUBLICATION = "awaiting_publication"


def effective_status(run: WorkflowRun) -> str:
    """Return lifecycle-accurate status without rewriting legacy evidence."""

    if run.lifecycle_phase is not None:
        return run.status
    if run.status != "completed":
        return run.status
    publication = getattr(run, "publication", None)
    if publication is not None and publication.status == "pr_created":
        return "completed"
    post_change = (run.context or {}).get("post_change")
    if isinstance(post_change, dict):
        if post_change.get("status") == "completed":
            return AWAITING_PUBLICATION
        if post_change.get("status") == "failed":
            return VALIDATION_FAILED
    return CODING_COMPLETE


def effective_completed_at(run: WorkflowRun) -> datetime | None:
    """Only return an overall completion time, never legacy coding time."""

    if run.lifecycle_phase is not None:
        return run.completed_at
    publication = getattr(run, "publication", None)
    if run.status == "completed" and publication is not None and publication.status == "pr_created":
        return publication.updated_at
    if run.status in {"failed", "cancelled"}:
        return run.completed_at
    return None


def milestone_payload(run: WorkflowRun) -> dict[str, Any]:
    status = effective_status(run)
    if run.lifecycle_phase is not None:
        return {
            "phase": run.lifecycle_phase,
            "coding_status": run.coding_status,
            "downstream_status": run.downstream_status,
            "publication_status": run.publication_status,
            "coding_completed_at": run.coding_completed_at,
            "downstream_completed_at": run.downstream_completed_at,
            "publication_completed_at": run.publication_completed_at,
            "legacy_derived": False,
        }
    publication = getattr(run, "publication", None)
    post_change = (run.context or {}).get("post_change") or {}
    return {
        "phase": (
            "completed" if status == "completed" else
            "publication" if status == AWAITING_PUBLICATION else
            "downstream" if status == VALIDATION_FAILED else
            "coding"
        ),
        "coding_status": "completed" if run.status == "completed" else None,
        "downstream_status": post_change.get("status") if isinstance(post_change, dict) else None,
        "publication_status": getattr(publication, "status", None),
        "coding_completed_at": run.completed_at if run.status == "completed" else None,
        "downstream_completed_at": None,
        "publication_completed_at": getattr(publication, "updated_at", None) if status == "completed" else None,
        "legacy_derived": True,
    }
