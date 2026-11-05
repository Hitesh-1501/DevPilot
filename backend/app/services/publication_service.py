from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from ai.agents.coding_agent import PatchValidator
from ai.agents.coding_agent.schemas import CodeChangeResult
from ai.agents.task_breakdown.findings import InspectionArtifact
from ai.graph.state import ExecutionEvent
from app.models.github_account import GitHubAccount
from app.models.publication import WorkflowDocumentationDraft, WorkflowPublication, WorkflowReviewDecision
from app.models.user import User
from app.models.workflow import WorkflowRun
from app.repositories.publication_repository import PublicationRepository
from app.repositories.workflow_repository import WorkflowRepository
from app.schemas.publication import DocumentationDraftRequest
from app.services.engineering_plan_service import EngineeringPlanApprovalError, EngineeringPlanService
from app.services.github_account_client_service import GitHubAccountClientService
from github.branches import BranchManager, GitHubBranchProtectionError
from github.publication import (
    GitHubPublisher,
    PublicationBranchMismatchError,
    PublicationSourceChangedError,
    PublicationUncertainError,
    PublishFile,
)
from github.utils.exceptions import (
    GitHubAuthenticationError,
    GitHubConnectionError,
    GitHubError,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubRateLimitError,
    GitHubValidationError,
)


APPROVAL_TTL = timedelta(minutes=15)


class PublicationLifecycleError(Exception):
    def __init__(self, message: str, *, code: str = "PUBLICATION_NOT_READY", status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


class PublicationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.workflows = WorkflowRepository(db)
        self.repository = PublicationRepository(db)

    @staticmethod
    def _require_publication_account(run: WorkflowRun, account: GitHubAccount) -> None:
        repository = run.repository
        if repository.github_account_id != account.id:
            raise PublicationLifecycleError(
                "The connected GitHub account does not own this workflow repository.",
                code="PUBLICATION_ACCOUNT_MISMATCH",
                status_code=403,
            )
        if repository.availability_status != "available":
            raise PublicationLifecycleError(
                "Current GitHub access is unavailable. Reauthorize and synchronize before publishing.",
                code="GITHUB_REPOSITORY_UNAVAILABLE",
                status_code=409,
            )
        if repository.visibility.lower() == "private":
            scopes = {scope.lower() for scope in (account.granted_scopes or [])}
            if "repo" not in scopes or account.connection_status != "private_authorized":
                raise PublicationLifecycleError(
                    "Private repository publication requires GitHub reauthorization.",
                    code="PRIVATE_REPOSITORY_SCOPE_REQUIRED",
                    status_code=403,
                )

    @staticmethod
    def _safe_github_failure(error: GitHubError) -> tuple[str, str, int]:
        if isinstance(error, GitHubAuthenticationError):
            return (
                "GITHUB_REAUTHORIZATION_REQUIRED",
                "GitHub authorization is no longer valid. Reconnect the repository before publishing.",
                403,
            )
        if isinstance(error, GitHubRateLimitError):
            return (
                "GITHUB_RATE_LIMITED",
                "GitHub rate limiting prevented publication. Retry after the provider window resets.",
                429,
            )
        if isinstance(error, GitHubConnectionError):
            return (
                "GITHUB_PUBLICATION_CONNECTION_UNAVAILABLE",
                "GitHub could not be reached. Check the saved publication state before retrying.",
                503,
            )
        if isinstance(error, GitHubBranchProtectionError):
            return (
                "GITHUB_PROTECTED_BRANCH",
                "The publication branch is protected and cannot be updated by DevPilot.",
                409,
            )
        if isinstance(error, PublicationSourceChangedError):
            return (
                "PUBLICATION_SOURCE_CHANGED",
                "The pinned source revision changed on GitHub. Regenerate and review a new workflow before publishing.",
                409,
            )
        if isinstance(error, PublicationBranchMismatchError):
            return (
                "PUBLICATION_BRANCH_MISMATCH",
                "The saved publication branch no longer matches the verified commit. Reconcile the remote state before continuing.",
                409,
            )
        if isinstance(error, (GitHubPermissionError, GitHubNotFoundError)):
            return (
                "GITHUB_REPOSITORY_WRITE_DENIED",
                "Current GitHub permissions do not allow this repository publication. Reauthorize access and verify organization policy.",
                403,
            )
        if isinstance(error, GitHubValidationError):
            return (
                "GITHUB_PUBLICATION_VALIDATION_FAILED",
                "GitHub publication evidence no longer matches the approved request. Review the saved state before continuing.",
                409,
            )
        return (
            "GITHUB_PUBLICATION_FAILED",
            "GitHub could not complete the publication request.",
            502,
        )

    @staticmethod
    def _digest(value: Any) -> str:
        encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    @staticmethod
    def _source_identity(run: WorkflowRun) -> tuple[str, str]:
        context = run.context or {}
        branch = context.get("source_branch")
        revision = context.get("source_revision")
        if not isinstance(branch, str) or not branch.strip():
            raise PublicationLifecycleError(
                "The workflow has no verified pinned source branch. Historical publication cannot guess from current repository settings.",
                code="PUBLICATION_SOURCE_IDENTITY_MISSING",
                status_code=409,
            )
        if not isinstance(revision, str) or len(revision) != 40:
            raise PublicationLifecycleError(
                "The workflow has no verified pinned source revision.",
                code="PUBLICATION_SOURCE_IDENTITY_MISSING",
                status_code=409,
            )
        return branch.strip(), revision

    def proposal_snapshot(self, run: WorkflowRun) -> tuple[str, list[PublishFile], list[str]]:
        if run.status not in {
            "coding_complete", "validation_failed", "awaiting_publication", "completed"
        } or not run.tasks:
            raise PublicationLifecycleError("The workflow must be completed before publication review.")
        source_branch, source_revision = self._source_identity(run)
        trusted = (run.context or {}).get("verified_file_contents") or {}
        if not isinstance(trusted, dict):
            trusted = {}
        normalized: list[dict[str, Any]] = []
        inspection_bindings: list[dict[str, str]] = []
        files: list[PublishFile] = []
        paths: list[str] = []
        seen: set[str] = set()
        validator = PatchValidator()
        for task in sorted(run.tasks, key=lambda item: item.get("order", 0)):
            if task.get("status") != "completed":
                raise PublicationLifecycleError(
                    "Every workflow task must have a completed validated outcome.",
                    code="PUBLICATION_TASK_INCOMPLETE",
                )
            code_change = task.get("code_change")
            findings = task.get("findings_artifact")
            if isinstance(code_change, dict) and isinstance(findings, dict):
                raise PublicationLifecycleError(
                    "A workflow task has ambiguous code and inspection outcomes.",
                    code="PUBLICATION_TASK_OUTCOME_INVALID",
                )
            if isinstance(findings, dict):
                try:
                    artifact = InspectionArtifact.model_validate(findings)
                except Exception as error:
                    raise PublicationLifecycleError(
                        "A persisted inspection artifact is malformed.",
                        code="PUBLICATION_INSPECTION_INVALID",
                    ) from error
                if artifact.status != "reviewed" or not artifact.reviewed_at:
                    raise PublicationLifecycleError(
                        "Every inspection task must have explicitly reviewed findings.",
                        code="PUBLICATION_INSPECTION_UNREVIEWED",
                    )
                if (
                    artifact.task_id != str(task.get("id"))
                    or artifact.plan_id != str(run.plan_id)
                    or artifact.source_revision != source_revision
                ):
                    raise PublicationLifecycleError(
                        "Inspection evidence does not match this task, plan and pinned source revision.",
                        code="PUBLICATION_INSPECTION_BINDING_INVALID",
                    )
                allowed_findings = set(task.get("related_files") or [])
                try:
                    finding_paths = [validator.sanitize_path(item.path) for item in artifact.findings]
                except Exception as error:
                    raise PublicationLifecycleError(
                        "Inspection evidence contains an invalid repository path.",
                        code="PUBLICATION_INSPECTION_SCOPE_INVALID",
                    ) from error
                if any(path not in allowed_findings for path in finding_paths):
                    raise PublicationLifecycleError(
                        "Inspection evidence is outside the approved task file scope.",
                        code="PUBLICATION_INSPECTION_SCOPE_INVALID",
                    )
                artifact_payload = artifact.model_dump(mode="json")
                inspection_bindings.append({
                    "task_id": artifact.task_id,
                    "plan_id": artifact.plan_id,
                    "source_revision": artifact.source_revision,
                    "artifact_sha256": self._digest(artifact_payload),
                })
                continue
            if not isinstance(code_change, dict):
                raise PublicationLifecycleError(
                    "Every workflow task must have a validated code proposal or reviewed inspection findings.",
                    code="PUBLICATION_TASK_OUTCOME_MISSING",
                )
            try:
                change = CodeChangeResult.model_validate(code_change)
            except Exception as error:
                raise PublicationLifecycleError("A persisted code proposal is malformed.") from error
            allowed = set(task.get("related_files") or [])
            creates = set(task.get("authorized_create_files") or [])
            config_scope = {path for path in allowed if PatchValidator.protected_reason(path, {path}) is None}
            validation = validator.validate_code_change(
                change,
                expected_task_id=str(task.get("id")),
                allowed_files=allowed,
                trusted_originals=trusted,
                authorized_create_files=creates,
                config_authorized_files=config_scope,
            )
            if not validation.is_valid:
                raise PublicationLifecycleError(
                    "A persisted code proposal no longer passes publication validation.",
                    code="PUBLICATION_PROPOSAL_INVALID",
                )
            for item in change.files:
                path = validator.sanitize_path(item.path)
                folded = path.casefold()
                if folded in seen:
                    raise PublicationLifecycleError(
                        f"Multiple proposals modify '{path}'; regenerate a single unambiguous final proposal.",
                        code="PUBLICATION_PROPOSAL_CONFLICT",
                    )
                seen.add(folded)
                paths.append(path)
                files.append(PublishFile(path=path, content=None if item.action.value == "delete" else item.new_content))
            normalized.append(change.model_dump(mode="json"))
        if not normalized:
            raise PublicationLifecycleError(
                "Publication requires at least one validated code proposal.",
                code="PUBLICATION_CODE_PROPOSAL_REQUIRED",
            )
        snapshot = {
            "workflow_id": str(run.id),
            "repository_id": str(run.repository_id),
            "issue_id": str(run.issue_id),
            "plan_id": str(run.plan_id),
            "source_branch": source_branch,
            "source_revision": source_revision,
            "changes": normalized,
        }
        # Preserve historical/code-only proposal digests while binding every
        # reviewed inspection into mixed-workflow review and approval.
        if inspection_bindings:
            snapshot["reviewed_inspections"] = inspection_bindings
        return self._digest(snapshot), files, paths

    async def _require_current_plan(self, run: WorkflowRun) -> None:
        plan = await EngineeringPlanService(self.db).get_by_id(run.plan_id)
        if plan is None:
            raise PublicationLifecycleError("The workflow plan no longer exists.")
        try:
            await EngineeringPlanService(self.db).require_current_valid_plan(plan)
        except EngineeringPlanApprovalError as error:
            raise PublicationLifecycleError(str(error), code="PUBLICATION_PLAN_STALE") from error

    async def lifecycle(self, run: WorkflowRun) -> dict[str, Any]:
        review = await self.repository.get_review(run.id)
        draft = await self.repository.get_draft(run.id)
        publication = await self.repository.get_publication(run.id)
        blockers: list[str] = []
        digest: str | None = None
        changed_files: list[str] = []
        try:
            digest, _, changed_files = self.proposal_snapshot(run)
            await self._require_current_plan(run)
        except PublicationLifecycleError as error:
            blockers.append(str(error))
        post_change = (run.context or {}).get("post_change") or {}
        testing_evidence = post_change.get("testing") if isinstance(post_change, dict) else None
        testing_status = ((testing_evidence or {}).get("status") if isinstance(testing_evidence, dict) else None)
        testing_evidence_digest = self._digest(testing_evidence) if isinstance(testing_evidence, dict) else None
        if post_change.get("status") != "completed":
            blockers.append("Post-change validation must complete successfully.")
        if testing_status == "failed":
            blockers.append("Failed tests block publication.")
        if review is None or review.decision != "approved":
            blockers.append("A human reviewer must approve the exact proposal.")
        elif review.proposal_digest != digest:
            blockers.append("The human review is stale for the current proposal.")
        if draft is None:
            blockers.append("Save the publication documentation draft.")
        elif draft.proposal_digest != digest:
            blockers.append("The documentation draft is stale for the current proposal.")
        return {
            "proposal_digest": digest,
            "ready": not blockers,
            "blockers": blockers,
            "changed_files": changed_files,
            "testing_status": testing_status,
            "testing_evidence_digest": testing_evidence_digest,
            "review": review,
            "documentation": draft,
            "publication": publication,
        }

    async def decide_review(self, run: WorkflowRun, user: User, decision: str, rationale: str):
        digest, _, _ = self.proposal_snapshot(run)
        await self._require_current_plan(run)
        if ((run.context or {}).get("post_change") or {}).get("status") != "completed":
            raise PublicationLifecycleError("Run post-change validation before human review.")
        row = await self.repository.get_review(run.id, for_update=True)
        publication = await self.repository.get_publication(run.id, for_update=True)
        if publication and publication.status in {"publishing", "changes_committed", "pr_created", "needs_reconciliation"}:
            raise PublicationLifecycleError(
                "Review is locked because this publication has remote state.",
                code="PUBLICATION_REMOTE_STATE_LOCKED", status_code=409,
            )
        if row is None:
            row = WorkflowReviewDecision(
                workflow_id=run.id, reviewer_user_id=user.id, decision=decision,
                rationale=rationale.strip(), proposal_digest=digest,
            )
            self.db.add(row)
        else:
            row.reviewer_user_id = user.id
            row.decision = decision
            row.rationale = rationale.strip()
            row.proposal_digest = digest
        if publication:
            self._invalidate_approval(publication)
        await self._set_run_publication(
            run, "review_pending",
            evidence={"decision": decision, "proposal_digest": digest},
        )
        await self.repository.flush()
        return row

    async def save_draft(self, run: WorkflowRun, request: DocumentationDraftRequest):
        digest, _, _ = self.proposal_snapshot(run)
        generated = (((run.context or {}).get("post_change") or {}).get("documentation") or {})
        if not generated:
            raise PublicationLifecycleError("Generate post-change documentation before saving a draft.")
        row = await self.repository.get_draft(run.id, for_update=True)
        publication = await self.repository.get_publication(run.id, for_update=True)
        if publication and publication.status in {"publishing", "changes_committed", "pr_created", "needs_reconciliation"}:
            raise PublicationLifecycleError(
                "Documentation is locked because this publication has remote state.",
                code="PUBLICATION_REMOTE_STATE_LOCKED", status_code=409,
            )
        if row is None:
            if request.expected_version is not None:
                raise PublicationLifecycleError("The documentation draft does not exist yet.", code="DRAFT_VERSION_CONFLICT", status_code=409)
            row = WorkflowDocumentationDraft(
                workflow_id=run.id, repository_id=run.repository_id, issue_id=run.issue_id, plan_id=run.plan_id,
                proposal_digest=digest, version=1,
            )
            self.db.add(row)
        else:
            if request.expected_version != row.version:
                raise PublicationLifecycleError("The documentation draft changed; reload before saving.", code="DRAFT_VERSION_CONFLICT", status_code=409)
            if row.proposal_digest != digest:
                raise PublicationLifecycleError("The proposal changed; regenerate documentation before saving.", code="DRAFT_STALE", status_code=409)
            row.version += 1
        for field in (
            "pr_title", "pr_description", "changelog", "implementation_notes",
            "testing_summary", "review_summary", "known_limitations",
        ):
            setattr(row, field, getattr(request, field).strip())
        row.proposal_digest = digest
        if publication:
            self._invalidate_approval(publication)
        await self._set_run_publication(
            run, "draft_saved",
            evidence={"proposal_digest": digest, "draft_version": row.version},
        )
        await self.repository.flush()
        return row

    @staticmethod
    def _invalidate_approval(publication: WorkflowPublication) -> None:
        publication.status = "awaiting_approval"
        publication.approved_by_user_id = None
        publication.approved_at = None
        publication.tests_not_run_acknowledged = False

    def _approval_binding(
        self,
        run: WorkflowRun,
        *,
        proposal_digest: str,
        draft: WorkflowDocumentationDraft,
        review: WorkflowReviewDecision,
        head_branch: str,
        commit_message: str,
        testing_status: str | None,
        testing_evidence_digest: str | None,
    ) -> dict[str, Any]:
        base_branch, base_sha = self._source_identity(run)
        return {
            "workflow_id": str(run.id), "proposal_digest": proposal_digest,
            "documentation_version": draft.version, "repository": run.repository.full_name,
            "base_branch": base_branch,
            "base_sha": base_sha,
            "head_branch": head_branch, "commit_message": commit_message,
            "testing_status": testing_status,
            "testing_evidence_digest": testing_evidence_digest,
            "review": {
                "id": str(review.id), "decision": review.decision,
                "rationale": review.rationale, "updated_at": review.updated_at.isoformat(),
            },
        }

    async def prepare(self, run: WorkflowRun, user: User, account: GitHubAccount, commit_message: str):
        self._require_publication_account(run, account)
        state = await self.lifecycle(run)
        if not state["ready"]:
            raise PublicationLifecycleError("Publication is not ready: " + " ".join(state["blockers"]))
        digest = state["proposal_digest"]
        draft = state["documentation"]
        review = state["review"]
        assert digest and draft and review
        base_branch, base_sha = self._source_identity(run)
        head_branch = BranchManager.build_isolated_branch_name(run.issue.number, "publication")
        client = GitHubAccountClientService.create_client(account)
        try:
            await GitHubPublisher(client).verify_prepare_readiness(
                run.repository.owner, run.repository.name,
                base_branch=base_branch, base_sha=base_sha, head_branch=head_branch,
            )
        except GitHubError as error:
            code, message, status_code = self._safe_github_failure(error)
            raise PublicationLifecycleError(
                message,
                code=code,
                status_code=status_code,
            ) from error
        finally:
            await client.close()
        binding = self._approval_binding(
            run, proposal_digest=digest, draft=draft, review=review,
            head_branch=head_branch, commit_message=commit_message.strip(),
            testing_status=state["testing_status"],
            testing_evidence_digest=state["testing_evidence_digest"],
        )
        approval_digest = self._digest(binding)
        row = await self.repository.get_publication(run.id, for_update=True)
        if row and row.status in {"publishing", "changes_committed", "pr_created", "needs_reconciliation"}:
            if row.approval_digest != approval_digest:
                raise PublicationLifecycleError("Publication already has remote state and cannot be replaced.", code="PUBLICATION_RECONCILIATION_REQUIRED", status_code=409)
            return row
        if row is None:
            row = WorkflowPublication(workflow_id=run.id, requested_by_user_id=user.id)
            self.db.add(row)
        row.status = "awaiting_approval"
        row.proposal_digest = digest
        row.approval_digest = approval_digest
        row.documentation_version = draft.version
        row.source_repository = run.repository.full_name
        row.base_branch = base_branch
        row.base_sha = base_sha
        row.head_branch = head_branch
        row.commit_message = commit_message.strip()
        row.tests_not_run_acknowledged = False
        row.approved_by_user_id = None
        row.approved_at = None
        row.error_code = None
        row.error_message = None
        await self._set_run_publication(
            run, "approval_pending", evidence={"approval_digest": approval_digest}
        )
        await self.repository.flush()
        return row

    async def approve(self, run: WorkflowRun, user: User, approval_digest: str, acknowledge: bool):
        await self.repository.get_review(run.id, for_update=True)
        await self.repository.get_draft(run.id, for_update=True)
        row = await self.repository.get_publication(run.id, for_update=True)
        state = await self.lifecycle(run)
        if not state["ready"]:
            raise PublicationLifecycleError("Publication prerequisites changed; prepare it again.", code="PUBLICATION_STALE", status_code=409)
        if row is None or row.approval_digest != approval_digest:
            raise PublicationLifecycleError("Publication approval does not match the prepared proposal.", code="PUBLICATION_APPROVAL_MISMATCH", status_code=409)
        if row.proposal_digest != state["proposal_digest"] or row.documentation_version != state["documentation"].version:
            raise PublicationLifecycleError("The proposal or documentation changed; prepare another approval.", code="PUBLICATION_STALE", status_code=409)
        expected_digest = self._digest(self._approval_binding(
            run, proposal_digest=state["proposal_digest"], draft=state["documentation"],
            review=state["review"], head_branch=row.head_branch,
            commit_message=row.commit_message, testing_status=state["testing_status"],
            testing_evidence_digest=state["testing_evidence_digest"],
        ))
        if expected_digest != row.approval_digest:
            raise PublicationLifecycleError("The human review or testing evidence changed; prepare another approval.", code="PUBLICATION_STALE", status_code=409)
        if state["testing_status"] == "not_run" and not acknowledge:
            raise PublicationLifecycleError("Acknowledge that tests were not executed before approving publication.", code="TESTS_NOT_RUN_ACK_REQUIRED")
        if row.status in {"publishing", "pr_created", "needs_reconciliation"}:
            return row
        row.status = "changes_committed" if row.status == "changes_committed" else "approved"
        row.approved_by_user_id = user.id
        row.approved_at = datetime.now(timezone.utc)
        row.tests_not_run_acknowledged = bool(acknowledge)
        row.error_code = None
        row.error_message = None
        await self._set_run_publication(
            run, "approved", evidence={"approval_digest": row.approval_digest}
        )
        await self.repository.flush()
        return row

    async def publish(self, run: WorkflowRun, account: GitHubAccount, approval_digest: str):
        self._require_publication_account(run, account)
        row = await self.repository.get_publication(run.id, for_update=True)
        if row is None or row.approval_digest != approval_digest:
            raise PublicationLifecycleError("Publication approval does not match this request.", code="PUBLICATION_APPROVAL_MISMATCH", status_code=409)
        if row.status == "pr_created":
            return row
        if row.status == "needs_reconciliation":
            raise PublicationLifecycleError("Remote publication outcome is uncertain and requires reconciliation.", code="PUBLICATION_RECONCILIATION_REQUIRED", status_code=409)
        if row.status not in {"approved", "changes_committed"}:
            raise PublicationLifecycleError("Explicit final publication approval is required.", code="PUBLICATION_NOT_APPROVED", status_code=409)
        if row.approved_at is None or datetime.now(timezone.utc) - row.approved_at > APPROVAL_TTL:
            if row.status == "changes_committed":
                row.error_code = "PUBLICATION_REAPPROVAL_REQUIRED"
                row.error_message = "Final approval expired before pull request creation; approve the unchanged publication again."
            else:
                row.status = "approval_expired"
            await self._set_run_publication(
                run, "approval_expired", evidence={"approval_digest": row.approval_digest}
            )
            await self.repository.flush()
            await self.db.commit()
            raise PublicationLifecycleError("Publication approval expired; review and approve again.", code="PUBLICATION_APPROVAL_EXPIRED", status_code=409)
        state = await self.lifecycle(run)
        if not state["ready"] or row.proposal_digest != state["proposal_digest"] or row.documentation_version != state["documentation"].version:
            self._invalidate_approval(row)
            await self.repository.flush()
            await self.db.commit()
            raise PublicationLifecycleError("Publication inputs changed after approval.", code="PUBLICATION_STALE", status_code=409)
        expected_digest = self._digest(self._approval_binding(
            run, proposal_digest=state["proposal_digest"], draft=state["documentation"],
            review=state["review"], head_branch=row.head_branch,
            commit_message=row.commit_message, testing_status=state["testing_status"],
            testing_evidence_digest=state["testing_evidence_digest"],
        ))
        if expected_digest != row.approval_digest:
            raise PublicationLifecycleError(
                "Publication approval no longer matches the review or testing evidence.",
                code="PUBLICATION_STALE", status_code=409,
            )
        digest, files, _ = self.proposal_snapshot(run)
        if digest != row.proposal_digest:
            raise PublicationLifecycleError("Publication proposal changed after approval.", code="PUBLICATION_STALE", status_code=409)

        client = GitHubAccountClientService.create_client(account)
        publisher = GitHubPublisher(client)
        try:
            if row.status == "approved":
                row.status = "publishing"
                await self._set_run_publication(
                    run, "publishing", evidence={"approval_digest": row.approval_digest}
                )
                await self.repository.flush()
                await self.db.commit()
                try:
                    result = await publisher.publish_commit(
                        run.repository.owner, run.repository.name,
                        base_branch=row.base_branch, base_sha=row.base_sha, head_branch=row.head_branch,
                        message=row.commit_message, files=files,
                    )
                except PublicationUncertainError as error:
                    row = await self.repository.get_publication(run.id, for_update=True)
                    assert row
                    row.status = "needs_reconciliation"
                    row.error_code = "REMOTE_OUTCOME_UNCERTAIN"
                    row.error_message = str(error)
                    await self._set_run_publication(
                        run, "needs_reconciliation",
                        evidence={"approval_digest": row.approval_digest, "error_code": row.error_code},
                    )
                    await self.repository.flush()
                    return row
                row = await self.repository.get_publication(run.id, for_update=True)
                assert row
                row.status = "changes_committed"
                row.commit_sha = result["commit_sha"]
                row.branch_sha = result["branch_sha"]
                row.remote_state = {"commit_verified": True, "branch_verified": True}
                await self._set_run_publication(
                    run, "changes_committed", evidence={"commit_sha": row.commit_sha}
                )
                await self.repository.flush()
                await self.db.commit()

            row = await self.repository.get_publication(run.id, for_update=True)
            assert row
            if not row.commit_sha:
                raise PublicationLifecycleError(
                    "The saved publication has no verified commit for pull request creation.",
                    code="PUBLICATION_COMMIT_EVIDENCE_MISSING",
                    status_code=409,
                )
            await publisher.verify_pr_readiness(
                run.repository.owner,
                run.repository.name,
                base_branch=row.base_branch,
                base_sha=row.base_sha,
                head_branch=row.head_branch,
                commit_sha=row.commit_sha,
            )
            draft = await self.repository.get_draft(run.id)
            assert draft
            changed_file_summary = "\n".join(f"- `{item.path}`" for item in files)
            pr_body = (
                f"{draft.pr_description.rstrip()}\n\n"
                f"## Changed files\n{changed_file_summary}\n\n"
                f"## Testing evidence\n{draft.testing_summary or 'Unavailable.'}\n\n"
                f"## Review summary\n{draft.review_summary or 'Unavailable.'}\n\n"
                f"## Known limitations\n{draft.known_limitations or 'None recorded.'}\n\n"
                f"## Changelog\n{draft.changelog}"
            )
            try:
                pull = await publisher.create_pull_request(
                    run.repository.owner, run.repository.name,
                    head_branch=row.head_branch, base_branch=row.base_branch,
                    title=draft.pr_title, body=pr_body,
                )
            except PublicationUncertainError as error:
                row.status = "needs_reconciliation"
                row.error_code = "REMOTE_OUTCOME_UNCERTAIN"
                row.error_message = str(error)
                await self._set_run_publication(
                    run, "needs_reconciliation",
                    evidence={"approval_digest": row.approval_digest, "error_code": row.error_code},
                )
                await self.repository.flush()
                return row
            row.status = "pr_created"
            row.pr_number = pull["pr_number"]
            row.pr_url = pull["pr_url"]
            row.remote_state = {**(row.remote_state or {}), "pull_request_verified": True}
            row.error_code = None
            row.error_message = None
            await self._set_run_publication(
                run, "published", published=True,
                evidence={"pr_number": row.pr_number, "commit_sha": row.commit_sha},
            )
            await self.repository.flush()
            return row
        except GitHubError as error:
            row = await self.repository.get_publication(run.id, for_update=True)
            assert row
            # A verified commit/branch must remain immutable and retry only the
            # idempotent PR stage. Do not collapse remote progress into a
            # generic failure that could later be overwritten by preparation.
            row.status = "changes_committed" if row.commit_sha else "failed"
            row.error_code, row.error_message, _ = self._safe_github_failure(error)
            await self._set_run_publication(
                run, row.status,
                evidence={"error_code": row.error_code, "has_verified_commit": bool(row.commit_sha)},
            )
            await self.repository.flush()
            return row
        finally:
            await client.close()

    async def reconcile(self, run: WorkflowRun, account: GitHubAccount, approval_digest: str):
        self._require_publication_account(run, account)
        row = await self.repository.get_publication(run.id, for_update=True)
        if row is None or row.approval_digest != approval_digest:
            raise PublicationLifecycleError(
                "Publication approval does not match this request.",
                code="PUBLICATION_APPROVAL_MISMATCH", status_code=409,
            )
        if row.status == "pr_created":
            return row
        if row.status not in {"publishing", "needs_reconciliation", "changes_committed"}:
            raise PublicationLifecycleError(
                "This publication has no interrupted remote operation to reconcile.",
                code="PUBLICATION_RECONCILIATION_NOT_REQUIRED", status_code=409,
            )
        state = await self.lifecycle(run)
        if (
            not state["ready"]
            or row.proposal_digest != state["proposal_digest"]
            or row.documentation_version != state["documentation"].version
        ):
            raise PublicationLifecycleError(
                "Publication inputs changed; remote state requires manual review.",
                code="PUBLICATION_RECONCILIATION_REQUIRED", status_code=409,
            )
        expected_digest = self._digest(self._approval_binding(
            run, proposal_digest=state["proposal_digest"], draft=state["documentation"],
            review=state["review"], head_branch=row.head_branch,
            commit_message=row.commit_message, testing_status=state["testing_status"],
            testing_evidence_digest=state["testing_evidence_digest"],
        ))
        if expected_digest != row.approval_digest:
            raise PublicationLifecycleError(
                "The approved publication binding changed; remote state requires manual review.",
                code="PUBLICATION_RECONCILIATION_REQUIRED", status_code=409,
            )
        _, files, _ = self.proposal_snapshot(run)
        client = GitHubAccountClientService.create_client(account)
        try:
            result = await GitHubPublisher(client).reconcile_publication(
                run.repository.owner, run.repository.name,
                base_branch=row.base_branch, base_sha=row.base_sha,
                head_branch=row.head_branch, message=row.commit_message, files=files,
            )
        except GitHubError as error:
            row.status = "needs_reconciliation"
            code, message, _ = self._safe_github_failure(error)
            row.error_code = code
            row.error_message = message
            await self._set_run_publication(
                run, "needs_reconciliation",
                evidence={"approval_digest": row.approval_digest, "error_code": row.error_code},
            )
            await self.repository.flush()
            return row
        finally:
            await client.close()
        if result["status"] == "unresolved":
            row.status = "needs_reconciliation"
            row.error_code = "MANUAL_RECONCILIATION_REQUIRED"
            row.error_message = result["reason"]
            await self._set_run_publication(
                run, "needs_reconciliation",
                evidence={"approval_digest": row.approval_digest, "error_code": row.error_code},
            )
            await self.repository.flush()
            return row
        row.commit_sha = result["commit_sha"]
        row.branch_sha = result["branch_sha"]
        row.remote_state = {**(row.remote_state or {}), "commit_verified": True, "branch_verified": True}
        if result["status"] == "pr_created":
            row.status = "pr_created"
            row.pr_number = result["pr_number"]
            row.pr_url = result["pr_url"]
            row.remote_state = {**row.remote_state, "pull_request_verified": True}
            await self._set_run_publication(
                run, "published", published=True,
                evidence={"pr_number": row.pr_number, "commit_sha": row.commit_sha},
            )
        else:
            row.status = "changes_committed"
            await self._set_run_publication(
                run, "changes_committed", evidence={"commit_sha": row.commit_sha}
            )
            if row.approved_at is None or datetime.now(timezone.utc) - row.approved_at > APPROVAL_TTL:
                row.error_code = "PUBLICATION_REAPPROVAL_REQUIRED"
                row.error_message = "The commit is verified; renew final approval before creating the pull request."
            else:
                row.error_code = None
                row.error_message = None
        await self.repository.flush()
        return row

    async def _set_run_publication(
        self,
        run: WorkflowRun,
        status: str,
        *,
        published: bool = False,
        evidence: dict[str, Any] | None = None,
    ) -> None:
        now = datetime.now(timezone.utc)
        run.lifecycle_phase = "completed" if published else "publication"
        run.publication_status = status
        if published:
            run.status = "completed"
            run.publication_completed_at = now
            run.completed_at = now
            run.current_stage = "publication"
        elif run.lifecycle_phase is not None:
            run.status = "awaiting_publication"
            run.completed_at = None

        safe_evidence = evidence or {}
        key_payload = json.dumps(
            {"status": status, "evidence": safe_evidence},
            sort_keys=True, separators=(",", ":"), default=str,
        )
        event_key = f"publication:{status}:{hashlib.sha256(key_payload.encode()).hexdigest()[:24]}"
        messages = {
            "review_pending": "Human review decision saved for the bound proposal.",
            "draft_saved": "Publication documentation draft saved.",
            "approval_pending": "Publication prepared and awaiting explicit human approval.",
            "approved": "Explicit publication approval saved.",
            "approval_expired": "Publication approval expired before completion.",
            "publishing": "Approved publication operation started.",
            "changes_committed": "Remote commit evidence saved; pull request remains pending.",
            "needs_reconciliation": "Remote publication outcome requires reconciliation.",
            "failed": "Publication failed before a verified pull request was saved.",
            "published": "Pull request creation verified and saved.",
        }
        await self.workflows.append_event_once(
            run,
            event_key=event_key,
            event=ExecutionEvent(
                stage="publication", agent="Publication Agent",
                status="completed" if published else "failed" if status in {"failed", "approval_expired", "needs_reconciliation"} else "running" if status == "publishing" else "pending",
                message=messages.get(status, "Publication state updated."),
                data={"publication_status": status, **safe_evidence},
            ).model_dump(mode="json"),
        )

