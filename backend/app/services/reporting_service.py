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
    def _evidence(run: WorkflowRun, review=None, draft=None) -> dict:
        milestones = milestone_payload(run)
        publication = run.publication
        publication_evidence = ({
            "id": str(publication.id), "status": publication.status,
            "proposal_digest": publication.proposal_digest,
            "approval_digest": publication.approval_digest,
            "documentation_version": publication.documentation_version,
            "pr_number": publication.pr_number, "pr_url": publication.pr_url,
        } if publication else None)
        review_evidence = ({
            "id": str(review.id), "decision": review.decision,
            "reviewer_user_id": str(review.reviewer_user_id),
            "proposal_digest": review.proposal_digest,
        } if review else None)
        documentation_evidence = ({
            "id": str(draft.id), "version": draft.version,
            "proposal_digest": draft.proposal_digest,
            "content_digest": _digest({
                "pr_title": draft.pr_title,
                "pr_description": draft.pr_description,
                "changelog": draft.changelog,
                "implementation_notes": draft.implementation_notes,
                "testing_summary": draft.testing_summary,
                "review_summary": draft.review_summary,
                "known_limitations": draft.known_limitations,
            }),
        } if draft else None)
        return {
            "workflow_id": str(run.id), "repository_id": str(run.repository_id),
            "issue": {"id": str(run.issue_id), "number": run.issue.number, "title": run.issue.title},
            "source": {"branch": (run.context or {}).get("source_branch"), "revision": (run.context or {}).get("source_revision")},
            "outcome": effective_status(run), **milestones,
            "tasks": run.tasks or [], "post_change": (run.context or {}).get("post_change") or {},
            "publication": publication_evidence,
            "human_review": review_evidence,
            "documentation": documentation_evidence,
            "errors": run.errors or [],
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
        review = await self.repository.review_decision(run.id)
        draft = await self.repository.documentation_draft(run.id)
        evidence = self._evidence(run, review, draft)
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
        review = await self.repository.review_decision(run.id)
        draft = await self.repository.documentation_draft(run.id)
        if report.evidence_digest != _digest(self._evidence(run, review, draft)):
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
        review = await self.repository.review_decision(run.id)
        publication = run.publication
        if review is None or review.decision != "approved":
            raise AppException("A saved human review approval is required.", status_code=409, code="KNOWLEDGE_REVIEW_REQUIRED")
        if review.proposal_digest != publication.proposal_digest:
            raise AppException(
                "The saved review is stale for the published proposal.",
                status_code=409, code="KNOWLEDGE_EVIDENCE_STALE",
            )
        draft = await self.repository.documentation_draft(run.id)
        if (
            draft is None
            or draft.workflow_id != run.id
            or draft.repository_id != run.repository_id
            or draft.issue_id != run.issue_id
            or draft.plan_id != run.plan_id
        ):
            raise AppException(
                "The publication documentation required for knowledge ingestion is unavailable.",
                status_code=409, code="KNOWLEDGE_DOCUMENTATION_REQUIRED",
            )
        if (
            draft.proposal_digest != publication.proposal_digest
            or draft.version != publication.documentation_version
        ):
            raise AppException(
                "The saved documentation is stale for the published proposal.",
                status_code=409, code="KNOWLEDGE_EVIDENCE_STALE",
            )
        if publication.approved_by_user_id is None or publication.approved_at is None:
            raise AppException(
                "The publication does not contain a saved human approval.",
                status_code=409, code="KNOWLEDGE_REVIEW_REQUIRED",
            )
        report = await self.generate(user_id, run.id)
        existing = await self.repository.knowledge_for_report(report.id)
        if existing is not None:
            return existing
        labels = [str(item)[:100] for item in (run.issue.labels or [])[:20]]
        words = re.findall(
            r"[a-z0-9][a-z0-9_-]{1,30}",
            f"{run.issue.title} {' '.join(labels)}".lower(),
        )[:16]
        solution_summary = (draft.implementation_notes or draft.pr_description).strip()[:6000]
        if not solution_summary:
            raise AppException(
                "The approved publication does not contain a reusable solution summary.",
                status_code=409, code="KNOWLEDGE_SOLUTION_REQUIRED",
            )
        post_change = (run.context or {}).get("post_change") or {}
        lessons: list[dict[str, str]] = []

        def add_lessons(kind: str, values, limit: int) -> None:
            if not isinstance(values, list):
                return
            for value in values[:limit]:
                text = str(value).strip()
                if text and not any(item["text"] == text[:1000] for item in lessons):
                    lessons.append({"kind": kind, "text": text[:1000]})

        review_result = post_change.get("review") if isinstance(post_change, dict) else {}
        for finding in ((review_result or {}).get("findings") or [])[:8]:
            if isinstance(finding, dict):
                recommendation = finding.get("recommendation")
                if recommendation:
                    add_lessons("review_recommendation", [recommendation], 1)
        testing = post_change.get("testing") if isinstance(post_change, dict) else {}
        impact = post_change.get("impact") if isinstance(post_change, dict) else {}
        add_lessons("testing_limitation", (testing or {}).get("limitations"), 6)
        add_lessons("regression_recommendation", (impact or {}).get("regression_recommendations"), 6)
        if draft.known_limitations.strip():
            add_lessons("known_limitation", [draft.known_limitations], 1)
        issue_context = {
            "issue_id": str(run.issue_id), "number": run.issue.number,
            "title": run.issue.title[:500], "state": run.issue.state, "labels": labels,
        }
        provenance = [
            {"kind": "workflow_report_artifact", "id": str(report.id), "digest": report.evidence_digest},
            {"kind": "workflow_run", "id": str(run.id)},
            {"kind": "repository", "id": str(run.repository_id)},
            {"kind": "engineering_plan", "id": str(run.plan_id)},
            {"kind": "issue", "id": str(run.issue_id)},
            {
                "kind": "source_snapshot", "branch": report.source_branch,
                "revision": report.source_revision,
            },
            {"kind": "human_review", "id": str(review.id), "proposal_digest": review.proposal_digest},
            {"kind": "documentation_draft", "id": str(draft.id), "version": draft.version},
            {"kind": "publication", "id": str(publication.id), "approval_digest": publication.approval_digest},
        ]
        return await self.repository.create_knowledge(
            report_artifact_id=report.id, workflow_id=run.id, repository_id=run.repository_id,
            github_account_id=run.repository.github_account_id, issue_id=run.issue_id,
            review_decision_id=review.id, publication_id=publication.id, schema_version=2,
            evidence_digest=report.evidence_digest, title=run.issue.title[:300],
            summary=solution_summary[:4000], issue_context=issue_context,
            solution_summary=solution_summary, lessons_learned=lessons, provenance=provenance,
            keywords=words,
            source_revision=report.source_revision, trust_label="untrusted_supplemental",
        )

    async def search(self, user_id: uuid.UUID, repository_id: uuid.UUID, query: str, limit: int):
        candidates = await self.repository.search_knowledge(
            user_id=user_id, repository_id=repository_id, query=query.strip(),
            limit=min(max(limit * 4, 20), 40),
        )
        current: list[SolutionKnowledge] = []
        for item in candidates:
            run = await self.repository.owned_run(user_id, item.workflow_id)
            if run is None:
                continue
            review = await self.repository.review_decision(run.id)
            draft = await self.repository.documentation_draft(run.id)
            if item.evidence_digest != _digest(self._evidence(run, review, draft)):
                continue
            current.append(item)
            if len(current) == limit:
                break
        return current
