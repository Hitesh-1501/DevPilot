from __future__ import annotations

import hashlib
import json
import re
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from ai.reporting.main import ReportingAgent
from app.core.exceptions import AppException
from app.models.reporting import SolutionKnowledge, WorkflowReportArtifact
from app.models.workflow import WorkflowRun
from app.repositories.reporting_repository import ReportingRepository
from app.services.workflow_lifecycle import effective_status, milestone_payload


def _digest(value: dict) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode()).hexdigest()


class ReportingService:
    def __init__(self, db: AsyncSession) -> None:
        self.repository = ReportingRepository(db)
        self.agent = ReportingAgent()

    @staticmethod
    def _evidence(run: WorkflowRun) -> dict:
        milestones = milestone_payload(run)
        publication = run.publication
        publication_evidence = ({
            "id": str(publication.id), "status": publication.status,
            "proposal_digest": publication.proposal_digest,
            "approval_digest": publication.approval_digest,
            "pr_number": publication.pr_number, "pr_url": publication.pr_url,
        } if publication else None)
        return {
            "workflow_id": str(run.id), "repository_id": str(run.repository_id),
            "issue": {"id": str(run.issue_id), "number": run.issue.number, "title": run.issue.title},
            "source": {"branch": (run.context or {}).get("source_branch"), "revision": (run.context or {}).get("source_revision")},
            "outcome": effective_status(run), **milestones,
            "tasks": run.tasks or [], "post_change": (run.context or {}).get("post_change") or {},
            "publication": publication_evidence, "errors": run.errors or [],
            "provenance": [
                {"kind": "workflow_run", "id": str(run.id)},
                {"kind": "engineering_plan", "id": str(run.plan_id)},
                *([{"kind": "publication", "id": str(publication.id)}] if publication else []),
            ],
        }

    async def generate(self, user_id: uuid.UUID, run_id: uuid.UUID) -> WorkflowReportArtifact:
        run = await self.repository.owned_run(user_id, run_id)
        if run is None:
            raise AppException("Workflow report not found.", status_code=404, code="REPORT_NOT_FOUND")
        evidence = self._evidence(run)
        evidence_digest = _digest(evidence)
        existing = await self.repository.report_by_digest(run.id, evidence_digest)
        if existing is not None:
            return existing
        latest = await self.repository.latest_report(run.id)
        return await self.repository.create_report(
            workflow_id=run.id, repository_id=run.repository_id,
            github_account_id=run.repository.github_account_id,
            version=(latest.version + 1 if latest else 1), schema_version=self.agent.schema_version,
            evidence_digest=evidence_digest,
            source_branch=(run.context or {}).get("source_branch"),
            source_revision=(run.context or {}).get("source_revision"),
            outcome=effective_status(run), artifact=self.agent.render(evidence),
        )

    async def latest(self, user_id: uuid.UUID, run_id: uuid.UUID) -> WorkflowReportArtifact:
        run = await self.repository.owned_run(user_id, run_id)
        if run is None:
            raise AppException("Workflow report not found.", status_code=404, code="REPORT_NOT_FOUND")
        report = await self.repository.latest_report(run.id)
        if report is None:
            raise AppException("No evidence report has been generated yet.", status_code=404, code="REPORT_ARTIFACT_NOT_FOUND")
        if report.evidence_digest != _digest(self._evidence(run)):
            raise AppException(
                "The saved report is stale because workflow evidence changed. Generate a new version.",
                status_code=409, code="REPORT_ARTIFACT_STALE",
            )
        return report

    async def ingest_public_knowledge(self, user_id: uuid.UUID, run_id: uuid.UUID) -> SolutionKnowledge:
        run = await self.repository.owned_run(user_id, run_id)
        if run is None:
            raise AppException("Workflow report not found.", status_code=404, code="REPORT_NOT_FOUND")
        if run.repository.visibility != "public":
            raise AppException(
                "Private repository knowledge retention is disabled pending explicit policy approval.",
                status_code=409, code="PRIVATE_KNOWLEDGE_POLICY_REQUIRED",
            )
        if run.repository.availability_status != "available":
            raise AppException("Repository access must be reverified before knowledge ingestion.", status_code=409, code="KNOWLEDGE_ACCESS_REVOKED")
        if effective_status(run) != "completed" or not run.publication or run.publication.status != "pr_created":
            raise AppException("Only human-reviewed, published terminal evidence is eligible.", status_code=409, code="KNOWLEDGE_NOT_ELIGIBLE")
        review = await self.repository.approved_review(run.id)
        if review is None:
            raise AppException("A saved human review approval is required.", status_code=409, code="KNOWLEDGE_REVIEW_REQUIRED")
        report = await self.generate(user_id, run.id)
        existing = await self.repository.knowledge_for_report(report.id)
        if existing is not None:
            return existing
        words = re.findall(r"[a-z0-9][a-z0-9_-]{1,30}", run.issue.title.lower())[:12]
        task_summary = report.artifact.get("task_summary") or {}
        summary = (
            f"Published workflow completed {task_summary.get('completed', 0)} of "
            f"{task_summary.get('total', 0)} approved tasks; review and publication evidence are saved."
        )
        return await self.repository.create_knowledge(
            report_artifact_id=report.id, workflow_id=run.id, repository_id=run.repository_id,
            github_account_id=run.repository.github_account_id, evidence_digest=report.evidence_digest,
            title=run.issue.title[:300], summary=summary, keywords=words,
            source_revision=report.source_revision, trust_label="untrusted_supplemental",
        )

    async def search(self, user_id: uuid.UUID, repository_id: uuid.UUID, query: str, limit: int):
        return await self.repository.search_knowledge(
            user_id=user_id, repository_id=repository_id, query=query.strip(), limit=limit
        )
