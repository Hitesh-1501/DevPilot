"""Reviewable reuse of saved evidence; no provider calls or code execution."""
import re
from typing import Literal

from pydantic import BaseModel, Field


class InspectionFinding(BaseModel):
    path: str = Field(max_length=500)
    observation: str = Field(max_length=2000)
    provenance: Literal["saved_ai_inference"] = "saved_ai_inference"


class InspectionArtifact(BaseModel):
    task_id: str
    plan_id: str
    source_revision: str = Field(pattern=r"^[0-9a-fA-F]{40}$")
    status: Literal["review_required", "reviewed"] = "review_required"
    findings: list[InspectionFinding] = Field(min_length=1, max_length=12)
    limitations: str = "File contents were fetched at the pinned revision. Observations reuse saved AI inference, not independently verified behavior. No files changed or tests executed."
    reviewed_at: str | None = None


def saved_inspection(task: dict, context: dict, plan_id: str) -> InspectionArtifact:
    revision = context.get("source_revision", "")
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", revision):
        raise ValueError("Pinned revision missing")
    understanding = context.get("repository_understanding") or {}
    contents = context.get("verified_file_contents") or {}
    scope = set(task.get("related_files") or [])
    findings = []
    for item in understanding.get("relevant_files", [])[:12]:
        path = item.get("path", "")
        if path in scope and isinstance(contents.get(path), str):
            findings.append(InspectionFinding(path=path, observation=str(item.get("role") or item.get("reason") or "Saved repository context is available.")[:2000]))
    return InspectionArtifact(task_id=task["id"], plan_id=plan_id, source_revision=revision, findings=findings)
