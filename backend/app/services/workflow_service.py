from __future__ import annotations

import uuid
import asyncio
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from ai.agents.coding_agent import CodingAgent, PatchValidator
from ai.agents.coding_agent.acceptance import CodingAcceptanceError, require_code_task
from ai.agents.task_breakdown.execution import execution_method
from ai.agents.task_breakdown.findings import InspectionArtifact, saved_inspection
from ai.agents.engineering_planner.schemas import EngineeringPlanResult
from ai.agents.impact_analyzer import ImpactAnalyzerAgent
from ai.agents.issue_analyzer.schemas import IssueAnalysisResult
from ai.agents.post_change_schemas import PostChangeResult, TestingResult
from ai.agents.review_agent import ReviewAgent
from ai.agents.testing_agent import (
    TestingAgent,
    TestingWorkspaceError,
    materialize_testing_workspace,
    proposal_digest,
)
from ai.context.issue_context import RepositoryContext
from ai.documentation.main import DocumentationAgent
from ai.llm.base import LLMClient, LLMGenerationError
from ai.llm.mock_client import MockLLMClient
from ai.execution import (
    c_runtime_profile,
    cpp_runtime_profile,
    DockerTestRunner,
    go_runtime_profile,
    java_runtime_profile,
    kotlin_runtime_profile,
    RuntimeProfileConfigurationError,
    javascript_runtime_profile,
    python_runtime_profile,
    rust_runtime_profile,
    typescript_runtime_profile,
)
from ai.graph.devpilot_graph import (
    GraphDependencies,
    build_devpilot_graph,
    initial_state,
)
from ai.graph.state import DevPilotState, ExecutableTask, ExecutionEvent, RepositoryUnderstanding, StageStatus, TaskStatus, WorkflowStage, WorkflowStatus, coding_stage_status
from ai.graph.transitions import cancel_open_stages, transition_stage
from app.services.coding_diagnostics import diagnostic
from ai.memory.context_manager import ContextManager
from app.models.engineering_plan import EngineeringPlan, EngineeringPlanStatus, PlanApprovalStatus
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.issue_analysis import IssueAnalysis
from app.models.repository import Repository
from app.models.workflow import WorkflowExecutionAttempt, WorkflowRun
from app.core.config import settings
from app.repositories.workflow_repository import WorkflowClaimBusy, WorkflowRepository
from app.services.workflow_lifecycle import AWAITING_PUBLICATION, CODING_COMPLETE, VALIDATION_FAILED
from app.repositories.issue_analysis_repository import IssueAnalysisRepository
from app.services.github_account_client_service import GitHubAccountClientService
from app.services.github_repository_reader import GitHubRepositorySource
from app.services.llm_client_factory import get_llm_client
from app.services.engineering_plan_service import EngineeringPlanService, EngineeringPlanApprovalError
from github.branches import BranchManager
from github.repositories.contents import RepositoryContentFetcher
from github.utils.exceptions import GitHubConnectionError, GitHubNotFoundError, GitHubPermissionError, GitHubRateLimitError, GitHubValidationError

CANCELLABLE = (
    WorkflowStatus.RUNNING.value,
    WorkflowStatus.READY_FOR_EXECUTION.value,
    CODING_COMPLETE,
    VALIDATION_FAILED,
    AWAITING_PUBLICATION,
)
ATTEMPT_LEASE = timedelta(minutes=15)

TASK_IDENTITY_FIELDS = (
    "id", "title", "description", "type", "priority", "dependencies",
    "estimated_complexity", "related_files", "related_files_verified",
    "authorized_create_files", "scope_resolutions", "expected_outcome", "order",
)


def task_snapshot_digest(tasks: list[dict]) -> str:
    """Fingerprint immutable execution inputs without mutable status/results."""
    snapshot = [
        {field: task.get(field) for field in TASK_IDENTITY_FIELDS}
        for task in sorted(tasks, key=lambda item: (int(item.get("order", 0)), str(item.get("id", ""))))
    ]
    payload = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def dependency_task_ids(tasks: list[dict], task: dict) -> set[str]:
    """Return the exact transitive prerequisite set for one saved task.

    Proposed content is a valid baseline only when it came from a completed
    dependency. Task display order alone must not make unrelated proposals part
    of another task's trusted source context.
    """

    by_id = {item.get("id"): item for item in tasks if isinstance(item.get("id"), str)}
    pending = list(task.get("dependencies") or [])
    result: set[str] = set()
    while pending:
        dependency_id = pending.pop()
        if dependency_id in result:
            continue
        dependency = by_id.get(dependency_id)
        if dependency is None:
            continue
        result.add(dependency_id)
        pending.extend(dependency.get("dependencies") or [])
    return result


def dependency_ordered_tasks(tasks: list[dict]) -> list[dict]:
    """Return the persisted task graph in deterministic dependency order."""
    task_ids = [str(task.get("id")) for task in tasks]
    if any(task_id in {"", "None"} for task_id in task_ids) or len(set(task_ids)) != len(task_ids):
        raise TestingWorkspaceError("The saved task dependency graph has missing or duplicate task IDs.")
    remaining = {str(task.get("id")): task for task in tasks}
    ordered: list[dict] = []
    emitted: set[str] = set()
    while remaining:
        eligible = [
            task for task in remaining.values()
            if set(task.get("dependencies") or []) <= emitted
        ]
        if not eligible:
            raise TestingWorkspaceError("The saved task dependency graph is incomplete or cyclic.")
        selected = min(eligible, key=lambda item: (int(item.get("order", 0)), str(item.get("id", ""))))
        task_id = str(selected.get("id"))
        ordered.append(selected)
        emitted.add(task_id)
        remaining.pop(task_id)
    return ordered


class WorkflowStartError(Exception):
    """The workflow can't be started (e.g. plan not approved)."""


class WorkflowCancelError(Exception):
    """The run is already finished and can't be cancelled."""


class WorkflowTaskError(Exception):
    def __init__(self, message: str, *, code: str = "TASK_NOT_EXECUTABLE", status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


class WorkflowPostChangeError(Exception):
    def __init__(self, message: str, *, code: str = "POST_CHANGE_NOT_READY", status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


class WorkflowService:
    """Starts, runs and reads LangGraph workflow runs."""

    def __init__(self, db: AsyncSession, llm_client: LLMClient | None = None) -> None:
        self._repository = WorkflowRepository(db)
        self._llm_client = llm_client  # explicit client (tests); else configured one
        self._attempt_id: uuid.UUID | None = None
        self._attempt_owner: uuid.UUID | None = None

    async def _claim_attempt(
        self,
        run: WorkflowRun,
        *,
        kind: str,
        task_id: str | None,
        request_id: str | None,
        binding_digest: str,
    ) -> WorkflowExecutionAttempt | None:
        """Claim durable ownership while the caller holds the workflow lock."""

        now = datetime.now(timezone.utc)
        if request_id:
            previous = await self._repository.get_attempt_by_request(run.id, kind, request_id)
            if previous is not None:
                if previous.status == "completed":
                    return None
                if previous.status == "active" and previous.lease_expires_at > now:
                    raise WorkflowClaimBusy("This execution request is already running.")
                raise WorkflowClaimBusy("This execution request already has a saved outcome.")
        active = await self._repository.get_active_attempt_for_update(run.id)
        if active is not None:
            if active.lease_expires_at > now:
                raise WorkflowClaimBusy("Another worker already owns workflow execution.")
            active.status = "expired"
            active.active_key = None
            active.finished_at = now
            active.error_code = "EXECUTION_LEASE_EXPIRED"
            if active.task_id:
                tasks = [dict(item) for item in (run.tasks or [])]
                for item in tasks:
                    if item.get("id") == active.task_id and item.get("status") == TaskStatus.IN_PROGRESS.value:
                        item["status"] = TaskStatus.FAILED.value
                        item["diagnostic"] = diagnostic(
                            "EXECUTION_LEASE_EXPIRED", phase="execution", retryable=True, blocked=False
                        )
                run.tasks = tasks
        owner = uuid.uuid4()
        attempt = await self._repository.create_attempt(
            run_id=run.id,
            kind=kind,
            task_id=task_id,
            request_id=request_id,
            owner_token=owner,
            status="active",
            active_key="active",
            binding_digest=binding_digest,
            lease_expires_at=now + ATTEMPT_LEASE,
        )
        self._attempt_id = attempt.id
        self._attempt_owner = owner
        return attempt

    async def _recover_expired_owner(self, run: WorkflowRun) -> None:
        active = await self._repository.get_active_attempt_for_update(run.id)
        now = datetime.now(timezone.utc)
        if active is None or active.lease_expires_at > now:
            return
        active.status = "expired"
        active.active_key = None
        active.finished_at = now
        active.error_code = "EXECUTION_LEASE_EXPIRED"
        if active.kind == "coding" and active.task_id:
            tasks = [dict(item) for item in (run.tasks or [])]
            for item in tasks:
                if item.get("id") == active.task_id and item.get("status") == TaskStatus.IN_PROGRESS.value:
                    item["status"] = TaskStatus.FAILED.value
                    item["diagnostic"] = diagnostic(
                        "EXECUTION_LEASE_EXPIRED", phase="execution", retryable=True, blocked=False
                    )
            run.tasks = tasks
            run.status = WorkflowStatus.READY_FOR_EXECUTION.value
            run.coding_status = "failed"
        elif active.kind == "post_change":
            run.status = VALIDATION_FAILED
            run.downstream_status = "failed"

    async def _reacquire_attempt(self, run_id: uuid.UUID) -> tuple[WorkflowRun, WorkflowExecutionAttempt]:
        """Reacquire ownership for compare-and-save after external work."""

        await self._repository.db.commit()
        run = await self._repository.get_by_id_for_update(run_id)
        attempt = (
            await self._repository.get_attempt_for_update(self._attempt_id)
            if self._attempt_id else None
        )
        if run is None or attempt is None:
            raise WorkflowClaimBusy("The saved execution attempt no longer exists.")
        if (
            attempt.status != "active"
            or attempt.active_key != "active"
            or attempt.owner_token != self._attempt_owner
            or run.status == WorkflowStatus.CANCELLED.value
        ):
            raise WorkflowClaimBusy("This execution attempt no longer owns the workflow result.")
        return run, attempt

    @staticmethod
    def _finish_attempt(
        attempt: WorkflowExecutionAttempt, status: str, error_code: str | None = None
    ) -> None:
        attempt.status = status
        attempt.active_key = None
        attempt.error_code = error_code
        attempt.finished_at = datetime.now(timezone.utc)

    def _resolve_llm(self) -> tuple[LLMClient | None, str | None]:
        """(client, reason it is unavailable).

        With no provider configured the factory returns the mock, whose
        output is placeholder text - so the analyzer is told "no AI"
        and degrades to the heuristic instead of showing mock results.
        """

        if self._llm_client is not None:
            return self._llm_client, None

        try:
            client = get_llm_client()
        except Exception:
            return None, "AI provider could not be initialised."

        if isinstance(client, MockLLMClient):
            return None, (
                "No AI provider is configured (GEMINI_API_KEY is not set), "
                "so only the heuristic repository analysis was used."
            )

        return client, None

    async def start_run(
        self,
        repository: Repository,
        github_account: GitHubAccount,
        issue: Issue,
        plan: EngineeringPlan,
        analysis: IssueAnalysis | None,
        *, request_id: str | None = None,
    ) -> WorkflowRun:
        if (issue.repository_id != repository.id or plan.issue_id != issue.id
                or analysis is None or analysis.id != plan.analysis_id or analysis.issue_id != issue.id):
            raise WorkflowStartError("Plan and analysis must belong to this issue.")
        try:
            await EngineeringPlanService(self._repository.db).require_current_valid_plan(plan)
        except EngineeringPlanApprovalError as error:
            raise WorkflowStartError(str(error)) from error
        if plan.status != EngineeringPlanStatus.COMPLETED.value:
            raise WorkflowStartError("The engineering plan is not completed.")

        if plan.approval_status != PlanApprovalStatus.APPROVED.value:
            raise WorkflowStartError(
                "The engineering plan must be approved before the AI workflow can start."
            )
        try:
            decision = await EngineeringPlanService(
                self._repository.db
            ).require_decision_binding(plan, actor_user_id=github_account.user_id)
        except EngineeringPlanApprovalError as error:
            raise WorkflowStartError(str(error)) from error
        source_branch = (plan.source_branch or "").strip()
        source_revision = (plan.source_revision or "").strip()
        if not source_branch or len(source_revision) != 40:
            raise WorkflowStartError(
                "This approved plan has no verified source branch and revision. Run a new analysis and approve a new plan."
            )

        # Double-click safe: reuse the open run for this plan.
        await self._repository.lock_plan_start(plan.id)
        if request_id:
            previous = await self._repository.get_start_request(plan.id, request_id)
            if previous is not None:
                return await self._reload(previous.id)
        open_run = await self._repository.get_open_run_for_plan(plan.id)

        if open_run is not None:
            return await self._reload(open_run.id)

        run = await self._repository.create(
            repository_id=repository.id, issue_id=issue.id, plan_id=plan.id
        )
        run.context = {
            **({"start_request_id": request_id} if request_id else {}),
            "source_branch": source_branch,
            "source_revision": source_revision,
        }

        llm_client, unavailable_reason = self._resolve_llm()

        try:
            github_client = GitHubAccountClientService.create_client(github_account)
        except Exception as error:  # e.g. missing/invalid GitHub credentials
            return await self._fail(run, f"Could not connect to GitHub: {error}")

        try:
            current_revision = await BranchManager(github_client).get_ref_sha(
                repository.owner, repository.name, source_branch
            )
            if current_revision != source_revision:
                raise WorkflowStartError(
                    "The approved source branch changed after planning. Run a new analysis and approve a new plan."
                )
            state = self._build_state(
                run, repository, issue, plan, analysis,
                source_branch=source_branch, source_revision=source_revision,
            )
            source = GitHubRepositorySource(github_client, source_ref=source_revision)
        except Exception as error:
            await github_client.close()
            return await self._fail(run, f"Could not pin the repository source revision: {error}")

        graph = build_devpilot_graph(
            GraphDependencies(
                source=source,
                llm_client=llm_client,
                llm_unavailable_reason=unavailable_reason,
            )
        )

        try:
            final = await graph.ainvoke(state)
        except Exception as error:
            return await self._fail(run, f"Workflow crashed: {error}")
        finally:
            await source.close()

        status = final.get("status", WorkflowStatus.FAILED.value)
        finished = status in (WorkflowStatus.FAILED.value, WorkflowStatus.READY_FOR_EXECUTION.value)

        verified_contents: dict[str, str] = {}
        remaining_chars = 40_000
        relevant = {
            item.path for item in getattr(final.get("repository_understanding"), "relevant_files", [])
        }
        for path, content in getattr(source, "read_files", {}).items():
            if path in relevant and len(content) <= remaining_chars:
                verified_contents[path] = content
                remaining_chars -= len(content)

        tasks = [task.model_dump(mode="json") for task in final.get("tasks", [])]
        for task in tasks:
            if task.get("agent") == "clarification":
                task["status"] = "pending"
                task["diagnostic"] = diagnostic("TASK_CLARIFICATION_REQUIRED", phase="task_acceptance", retryable=False, blocked=True)
            authorized_creates = set(task.get("authorized_create_files") or [])
            declared = list(dict.fromkeys(task.get("related_files", [])))
            existing = [path for path in declared if path not in authorized_creates]
            missing_evidence = [path for path in existing if path not in verified_contents]
            task["related_files"] = declared
            task["related_files_verified"] = bool(existing) and not missing_evidence
            if missing_evidence and task.get("agent") != "clarification":
                resolutions = task.get("scope_resolutions") or []
                unresolved = next(
                    (item for item in resolutions if item.get("requested_path") in missing_evidence),
                    None,
                )
                resolution_status = (unresolved or {}).get("status")
                code = {
                    "unique_basename": "TASK_SCOPE_REQUIRES_APPROVAL",
                    "ambiguous": "TASK_SCOPE_AMBIGUOUS",
                    "missing": "TASK_SCOPE_MISSING",
                    "invalid": "TASK_SCOPE_MISSING",
                }.get(resolution_status, "TASK_SCOPE_UNVERIFIED")
                task["status"] = TaskStatus.PENDING.value
                task_diagnostic = diagnostic(
                    code,
                    phase="repository_verification",
                    retryable=False,
                    blocked=True,
                )
                if unresolved:
                    task_diagnostic["path_resolution"] = unresolved
                    task_diagnostic["next_action"] = (
                        "Generate a new plan version with the resolved full path, review it, approve it, "
                        "and start a new workflow."
                    )
                task["diagnostic"] = task_diagnostic
        next_task = next(
            (
                task
                for task in sorted(tasks, key=lambda item: int(item.get("order", 0)))
                if task.get("status") == TaskStatus.READY.value
                and not (task.get("diagnostic") or {}).get("blocked")
            ),
            None,
        )
        final_events = [event.model_dump(mode="json") for event in final.get("events", [])]
        graph_task_id = final.get("current_task_id")
        next_task_id = next_task.get("id") if next_task else None
        if graph_task_id != next_task_id:
            final_events = [
                event
                for event in final_events
                if not (
                    event.get("stage") == WorkflowStage.COORDINATOR.value
                    and event.get("data", {}).get("task_id") == graph_task_id
                )
            ]
            if next_task_id:
                final_events.append(
                    ExecutionEvent(
                        stage=WorkflowStage.COORDINATOR.value,
                        agent="Coordinator Agent",
                        status="completed",
                        message=f"Task {next_task_id} is ready for its supported executor.",
                        data={"task_id": next_task_id},
                    ).model_dump(mode="json")
                )
            else:
                final_events.append(
                    ExecutionEvent(
                        stage=WorkflowStage.COORDINATOR.value,
                        agent="Coordinator Agent",
                        status="blocked",
                        message=(
                            "No task has repository-verified or explicitly authorized file scope. "
                            "Approve a corrected plan before implementation."
                        ),
                    ).model_dump(mode="json")
                )
        await self._repository.append_events(run, final_events)
        context = ContextManager().snapshot(final)
        if request_id:
            context["start_request_id"] = request_id
        context["verified_file_contents"] = verified_contents
        context["task_snapshot_sha256"] = task_snapshot_digest(tasks)
        context["source_branch"] = source_branch
        context["source_revision"] = source_revision
        context["plan_decision"] = (
            {
                "decision_id": str(decision.id),
                "decision": decision.decision,
                "plan_digest": decision.plan_digest,
                "decided_at": decision.decided_at.isoformat(),
            }
            if decision is not None
            else {"legacy": True, "decision": plan.approval_status}
        )

        await self._repository.save_result(
            run,
            status=status,
            current_stage=final.get("current_stage"),
            current_task_id=next_task_id,
            stage_status=final.get("stage_status", {}),
            tasks=tasks,
            context=context,
            errors=final.get("errors", []),
            completed_at=datetime.now(timezone.utc) if finished else None,
        )

        return await self._reload(run.id)

    async def get_run(self, run_id: uuid.UUID) -> WorkflowRun | None:
        return await self._repository.get_by_id(run_id)

    async def list_runs(
        self, github_account_id: uuid.UUID, issue_id: uuid.UUID | None = None
    ) -> list[WorkflowRun]:
        return await self._repository.list_for_account(github_account_id, issue_id=issue_id)

    async def cancel_run(self, run: WorkflowRun) -> WorkflowRun:
        try:
            locked = await self._repository.get_by_id_for_update(run.id)
        except WorkflowClaimBusy as error:
            raise WorkflowCancelError("Another request is updating this workflow; retry cancellation.") from error
        if locked is None:
            raise WorkflowCancelError("Workflow not found.")
        run = locked
        if run.status not in CANCELLABLE:
            raise WorkflowCancelError("This workflow has already finished.")

        active = await self._repository.get_active_attempt_for_update(run.id)
        if active is not None:
            self._finish_attempt(active, "cancelled", "WORKFLOW_CANCELLED")

        await self._repository.append_events(
            run,
            [
                ExecutionEvent(
                    stage=run.current_stage or WorkflowStage.COORDINATOR.value,
                    agent="Developer",
                    status="cancelled",
                    message="Workflow cancelled by the developer.",
                ).model_dump(mode="json")
            ],
        )
        await self._repository.save_result(
            run,
            status=WorkflowStatus.CANCELLED.value,
            current_stage=run.current_stage,
            current_task_id=run.current_task_id,
            stage_status=cancel_open_stages(run.stage_status, run.current_stage),
            tasks=run.tasks,
            context=run.context,
            errors=run.errors,
            completed_at=datetime.now(timezone.utc),
        )
        run.lifecycle_phase = "cancelled"
        if run.coding_status == "running":
            run.coding_status = "cancelled"
        if run.downstream_status == "running":
            run.downstream_status = "cancelled"
        return await self._reload(run.id)

    async def execute_task(
        self, run_id: uuid.UUID, task_id: str, github_account: GitHubAccount, *,
        review_findings: bool = False, request_id: str | None = None,
    ) -> WorkflowRun:
        """Atomically claim one eligible coding task and persist a validated proposal."""

        snapshot = await self._repository.get_by_id(run_id)
        if snapshot is None:
            raise WorkflowTaskError("Workflow not found.", code="WORKFLOW_NOT_FOUND", status_code=404)
        plan = await EngineeringPlanService(self._repository.db).get_by_id(snapshot.plan_id)
        if plan is None:
            raise WorkflowTaskError("The workflow engineering plan no longer exists.")
        try:
            await EngineeringPlanService(self._repository.db).require_current_valid_plan(plan)
        except EngineeringPlanApprovalError as error:
            raise WorkflowTaskError(str(error), code="WORKFLOW_PLAN_STALE") from error

        try:
            run = await self._repository.get_by_id_for_update(run_id)
        except WorkflowClaimBusy as error:
            raise WorkflowTaskError(str(error), code="TASK_EXECUTION_BUSY", status_code=409) from error
        if run is None or run.plan_id != plan.id:
            raise WorkflowTaskError("Workflow context changed. Refresh before executing.", code="WORKFLOW_STALE")
        if run.repository.github_account_id != github_account.id:
            raise WorkflowTaskError("Repository ownership does not match this workflow.", status_code=403)
        if request_id:
            previous = await self._repository.get_attempt_by_request(run.id, "coding", request_id)
            if previous is not None and previous.status == "completed":
                return await self._reload(run.id)
        await self._recover_expired_owner(run)
        active_attempt = await self._repository.get_active_attempt_for_update(run.id)
        if active_attempt is not None:
            raise WorkflowTaskError(
                "Another worker already owns workflow execution.",
                code="TASK_EXECUTION_BUSY", status_code=409,
            )
        if run.status != WorkflowStatus.READY_FOR_EXECUTION.value:
            raise WorkflowTaskError(f"Workflow cannot execute tasks in '{run.status}' state.")
        saved_digest = (run.context or {}).get("task_snapshot_sha256")
        if saved_digest is not None and (
            not isinstance(saved_digest, str)
            or not hmac.compare_digest(saved_digest, task_snapshot_digest(run.tasks or []))
        ):
            raise WorkflowTaskError(
                "The saved task snapshot no longer matches this workflow.",
                code="WORKFLOW_TASK_SNAPSHOT_INVALID",
                status_code=409,
            )

        matches = [(index, item) for index, item in enumerate(run.tasks or []) if item.get("id") == task_id]
        if len(matches) != 1:
            raise WorkflowTaskError("The requested task is unknown or duplicated in this workflow.")
        task_index, target = matches[0]
        target = dict(target)
        legacy_agent = target.get("agent") in {"testing_agent", "documentation_agent"}
        legacy_implementation_type = target.get("type") in {"testing", "documentation"}
        method = execution_method(target)
        if target.get("agent") not in {"coding_agent", "repository_inspection", "clarification"} and not (
            legacy_agent and legacy_implementation_type
        ):
            raise WorkflowTaskError("This task belongs to a different execution agent.", code="WRONG_TASK_AGENT")
        if legacy_agent:
            # Compatibility for pre-Day-7 persisted runs whose test/docs file
            # changes were assigned to agents that had no execution endpoint.
            target["agent"] = "coding_agent"
        status_by_id = {item.get("id"): item.get("status") for item in run.tasks or []}
        if any(status_by_id.get(dep) != TaskStatus.COMPLETED.value for dep in target.get("dependencies", [])):
            raise WorkflowTaskError("Complete all prerequisite tasks before running this task.", code="TASK_DEPENDENCY_INCOMPLETE", status_code=409)
        repairable_inspection = method == "repository_inspection" and (target.get("diagnostic") or {}).get("code") in {"NON_CODE_TASK_UNSUPPORTED", "INSPECTION_REVIEW_REQUIRED"}
        if target.get("status") not in (TaskStatus.READY.value, TaskStatus.FAILED.value) and not repairable_inspection:
            code = "TASK_ALREADY_COMPLETED" if target.get("status") == TaskStatus.COMPLETED.value else "TASK_NOT_READY"
            raise WorkflowTaskError("This task is not eligible for coding execution.", code=code, status_code=409)
        if (target.get("diagnostic") or {}).get("retryable") is False and not repairable_inspection:
            raise WorkflowTaskError("This task requires a revised plan or repository context before a new workflow can execute it.", code="TASK_REQUIRES_REPAIR", status_code=409)
        if method == "repository_inspection":
            return await self._inspect_task(run, task_id, target, review=review_findings)
        if review_findings:
            raise WorkflowTaskError("Only a saved inspection artifact can be reviewed.")
        if method == "clarification":
            return await self._fail_task(run, task_id, code="TASK_CLARIFICATION_REQUIRED", phase="task_acceptance", blocked=True, retryable=False)
        try:
            require_code_task(target)
        except CodingAcceptanceError as error:
            return await self._fail_task(run, task_id, code=error.code, phase="task_acceptance", blocked=True, retryable=False)
        authorized_creates = set(target.get("authorized_create_files") or [])
        existing_scope = set(target.get("related_files") or []) - authorized_creates
        if not target.get("related_files") or (existing_scope and not target.get("related_files_verified")):
            raise WorkflowTaskError(
                "This task has no verified or human-approved file scope.",
                code="TASK_SCOPE_UNVERIFIED",
            )

        source_revision = (run.context or {}).get("source_revision")
        source_branch = (run.context or {}).get("source_branch")
        if not isinstance(source_revision, str) or len(source_revision) != 40:
            raise WorkflowTaskError("The workflow has no valid pinned repository revision.", code="SOURCE_REVISION_MISSING")
        if not isinstance(source_branch, str) or not source_branch.strip():
            raise WorkflowTaskError("The workflow has no valid pinned source branch.", code="SOURCE_REVISION_MISSING")

        binding_digest = hashlib.sha256(
            f"{run.id}:{task_id}:{source_revision}:{(run.context or {}).get('task_snapshot_sha256')}".encode()
        ).hexdigest()
        try:
            attempt = await self._claim_attempt(
                run, kind="coding", task_id=task_id, request_id=request_id,
                binding_digest=binding_digest,
            )
        except WorkflowClaimBusy as error:
            raise WorkflowTaskError(str(error), code="TASK_EXECUTION_BUSY", status_code=409) from error
        if attempt is None:
            return await self._reload(run.id)

        tasks = [dict(item) for item in run.tasks]
        target["status"] = TaskStatus.IN_PROGRESS.value
        target.pop("diagnostic", None)
        tasks[task_index] = target
        stage_status = transition_stage(run.stage_status, WorkflowStage.CODING, StageStatus.RUNNING)
        await self._repository.save_result(
            run, status=WorkflowStatus.RUNNING.value, current_stage=WorkflowStage.CODING.value,
            current_task_id=task_id, stage_status=stage_status, tasks=tasks,
            context=run.context or {}, errors=run.errors or [], completed_at=None,
        )
        await self._repository.append_events(run, [ExecutionEvent(
            stage=WorkflowStage.CODING.value, agent="Coordinator Agent", status="running",
            message=f"Task {task_id} was atomically claimed for the Coding Agent.",
            data={"task_id": task_id},
        ).model_dump(mode="json")])
        # The claim and visible running state are durable before GitHub or AI
        # work starts. No workflow row lock spans the external operation.
        await self._repository.db.commit()

        try:
            client = GitHubAccountClientService.create_client(github_account)
        except Exception:
            return await self._fail_task(run, task_id, code="GITHUB_CLIENT_UNAVAILABLE", phase="repository_verification")

        branch: dict | None = None
        phase = "repository_verification"
        try:
            branch = await BranchManager(client).prepare_isolated_branch(
                run.repository.owner, run.repository.name, run.issue.number,
                "publication",
                expected_default_branch=run.repository.default_branch,
                source_branch=source_branch,
                source_sha=source_revision,
            )
            originals: dict[str, str] = {}
            fetcher = RepositoryContentFetcher(client)
            total_chars = 0
            for path in [item for item in target["related_files"][:12] if item not in authorized_creates]:
                fetched = await fetcher.get_file(
                    run.repository.owner, run.repository.name, path, source_revision,
                    max_bytes=40 * 1024,
                )
                if fetched.text is None:
                    raise WorkflowTaskError("Authorized source content is unavailable.", code="SOURCE_CONTENT_UNAVAILABLE")
                total_chars += len(fetched.text)
                if total_chars > 40_000:
                    raise WorkflowTaskError("Verified coding context exceeds the 40,000-character limit.", code="CODING_CONTEXT_INVALID")
                originals[path] = fetched.text

            # Validated prerequisite proposals form the in-memory baseline for
            # dependent tasks, including files absent at the pinned revision.
            # Unrelated completed tasks are deliberately excluded: display
            # order is not authorization or a dependency relationship.
            target_scope = set(target.get("related_files") or [])
            prerequisite_ids = dependency_task_ids(tasks, target)
            for prior in sorted(tasks, key=lambda item: int(item.get("order", 0))):
                if prior.get("id") not in prerequisite_ids or prior.get("status") != TaskStatus.COMPLETED.value:
                    continue
                for changed in (prior.get("code_change") or {}).get("files", []):
                    path = changed.get("path")
                    if path not in target_scope:
                        continue
                    if changed.get("action") == "delete":
                        originals.pop(path, None)
                    elif isinstance(changed.get("new_content"), str):
                        originals[path] = changed["new_content"]
                        authorized_creates.discard(path)

            analysis = await IssueAnalysisRepository(self._repository.db).get_by_id(plan.analysis_id)
            state = self._build_state(
                run, run.repository, run.issue, plan, analysis,
                source_branch=source_branch, source_revision=source_revision,
            )
            execution_tasks = [dict(item) for item in tasks]
            execution_tasks[task_index]["authorized_create_files"] = sorted(authorized_creates)
            state["tasks"] = [ExecutableTask.model_validate(item) for item in execution_tasks]
            state["current_task_id"] = task_id
            state["file_contents"] = originals
            state["repository_understanding"] = RepositoryUnderstanding.model_validate(
                (run.context or {}).get("repository_understanding") or {}
            )
            coding_context = ContextManager().for_stage(WorkflowStage.CODING, state, task_id)
            if {item.get("path") for item in coding_context.get("files", [])} != set(originals) | authorized_creates:
                raise WorkflowTaskError("Coding context does not match the verified task file scope.", code="CODING_CONTEXT_INVALID")

            # End the short read transaction before calling the provider.
            await self._repository.db.commit()

            llm_client, unavailable = self._resolve_llm()
            if llm_client is None:
                raise WorkflowTaskError(f"AI provider unavailable: {unavailable}", code="AI_PROVIDER_UNAVAILABLE")
            phase = "generation"
            change = await CodingAgent(llm_client).generate_code_change(coding_context)
            phase = "patch_validation"
            validation = PatchValidator().validate_code_change(
                change,
                expected_task_id=task_id,
                allowed_files=set(originals) | authorized_creates,
                trusted_originals=originals,
                authorized_create_files=authorized_creates,
                config_authorized_files=(),
            )
            if not validation.is_valid:
                raise WorkflowTaskError(
                    "Patch validation failed: " + "; ".join(validation.errors),
                    code="PATCH_VALIDATION_FAILED",
                )
        except CodingAcceptanceError as error:
            return await self._fail_task(run, task_id, branch=branch, code=error.code, phase="task_acceptance", blocked=error.blocked, retryable=error.retryable)
        except LLMGenerationError as error:
            return await self._fail_task(run, task_id, branch=branch, code=error.code, phase="generation", retryable=error.retryable, http_status=error.http_status)
        except WorkflowTaskError as error:
            return await self._fail_task(run, task_id, branch=branch, code=error.code, phase=phase)
        except GitHubPermissionError:
            return await self._fail_task(run, task_id, branch=branch, code="GITHUB_PERMISSION_REQUIRED", phase=phase, retryable=False)
        except GitHubRateLimitError:
            return await self._fail_task(run, task_id, branch=branch, code="GITHUB_RATE_LIMITED", phase=phase)
        except GitHubValidationError:
            return await self._fail_task(run, task_id, branch=branch, code="REPOSITORY_REVISION_INVALID", phase=phase, retryable=False)
        except GitHubNotFoundError:
            return await self._fail_task(run, task_id, branch=branch, code="REPOSITORY_NOT_FOUND", phase=phase)
        except GitHubConnectionError:
            return await self._fail_task(run, task_id, branch=branch, code="GITHUB_CONNECTION_FAILED", phase=phase)
        except Exception:
            return await self._fail_task(run, task_id, branch=branch, phase=phase)
        finally:
            try:
                await client.close()
            except Exception:
                # Cleanup must not replace a handled coding outcome or erase
                # its diagnostic when the API transaction commits.
                pass

        try:
            run, attempt = await self._reacquire_attempt(run_id)
        except WorkflowClaimBusy as error:
            raise WorkflowTaskError(str(error), code="TASK_EXECUTION_SUPERSEDED", status_code=409) from error
        tasks = [dict(item) for item in run.tasks]
        task_index = next(index for index, item in enumerate(tasks) if item.get("id") == task_id)
        target = dict(tasks[task_index])
        target["status"] = TaskStatus.COMPLETED.value
        target["branch"] = branch
        target["code_change"] = change.model_dump(mode="json")
        target["verification"] = {
            "proposal": "generated", "patch": "validated",
            "implementation_acceptance": "review_required",
            "tests": "not_run", "human_review": "pending",
            "source_revision": source_revision,
            "task_snapshot_sha256": (run.context or {}).get("task_snapshot_sha256"),
            "proposal_sha256": proposal_digest(change),
            "model_used": llm_client.model_name,
            "validated_files": validation.validated_files,
            "validation_warnings": validation.warnings,
        }
        tasks[task_index] = target
        completed_ids = {item["id"] for item in tasks if item.get("status") == TaskStatus.COMPLETED.value}
        for item in tasks:
            if item.get("status") == TaskStatus.PENDING.value and not (item.get("diagnostic") or {}).get("blocked") and set(item.get("dependencies", [])) <= completed_ids:
                item["status"] = TaskStatus.READY.value

        next_task = next((item for item in sorted(tasks, key=lambda x: int(x.get("order", 0))) if item.get("status") == TaskStatus.READY.value), None)
        all_completed = all(item.get("status") == TaskStatus.COMPLETED.value for item in tasks)
        stage_status = transition_stage(
            stage_status, WorkflowStage.CODING, coding_stage_status(tasks)
        )
        context = dict(run.context or {})
        context["branch"] = branch
        self._finish_attempt(attempt, "completed")
        await self._repository.append_events(run, [ExecutionEvent(
            stage=WorkflowStage.CODING.value, agent="Coding Agent", status="completed",
            message=f"Task {task_id} produced a validated proposal for developer review.",
            data={"task_id": task_id, "files": validation.validated_files, "branch": branch},
        ).model_dump(mode="json")])
        await self._repository.save_result(
            run, status=CODING_COMPLETE if all_completed else WorkflowStatus.READY_FOR_EXECUTION.value,
            current_stage=WorkflowStage.CODING.value,
            current_task_id=next_task.get("id") if next_task else None,
            stage_status=stage_status, tasks=tasks, context=context,
            errors=[error for error in (run.errors or []) if not error.startswith(f"{task_id}:")],
            completed_at=None,
        )
        run.lifecycle_phase = "downstream" if all_completed else "coding"
        run.coding_status = "completed" if all_completed else "running"
        run.coding_completed_at = datetime.now(timezone.utc) if all_completed else None
        return await self._reload(run.id)

    async def _inspect_task(self, run, task_id, target, *, review=False):
        context = run.context or {}
        existing = target.get("findings_artifact")
        if review:
            if not existing:
                raise WorkflowTaskError("Generate findings before reviewing them.")
            artifact = InspectionArtifact.model_validate(existing)
            if artifact.plan_id != str(run.plan_id) or artifact.task_id != task_id or artifact.source_revision != context.get("source_revision"):
                raise WorkflowTaskError("Inspection evidence does not match this saved plan and revision.")
            artifact.status = "reviewed"
            artifact.reviewed_at = datetime.now(timezone.utc).isoformat()
        else:
            if existing:
                return await self._reload(run.id)
            try:
                artifact = saved_inspection(target, context, str(run.plan_id))
            except ValueError:
                return await self._fail_task(run, task_id, code="TASK_SCOPE_UNVERIFIED", phase="inspection", blocked=True, retryable=False)
        tasks = [dict(item) for item in run.tasks]
        item = next(item for item in tasks if item["id"] == task_id)
        item["findings_artifact"] = artifact.model_dump(mode="json")
        item["agent"] = "repository_inspection"
        item["status"] = "completed" if review else "pending"
        item.pop("diagnostic", None)
        if not review:
            item["diagnostic"] = {"code": "INSPECTION_REVIEW_REQUIRED", "message": "Review the saved findings before completing this inspection task. No code changes were generated.", "phase": "inspection", "blocked": True, "retryable": False}
        completed = {t["id"] for t in tasks if t.get("status") == "completed"}
        for task in tasks:
            if task.get("status") == "pending" and not task.get("diagnostic") and set(task.get("dependencies", [])) <= completed:
                task["status"] = "ready"
        all_done = all(t.get("status") == "completed" for t in tasks)
        stages = transition_stage(run.stage_status, WorkflowStage.CODING, coding_stage_status(tasks))
        next_ready = next((t["id"] for t in tasks if t.get("status") == "ready"), None)
        await self._repository.save_result(run, status=CODING_COMPLETE if all_done else "ready_for_execution", current_stage="coding", current_task_id=None if all_done else (next_ready or task_id), stage_status=stages, tasks=tasks, context=context, errors=[e for e in run.errors if not e.startswith(f"{task_id}:")], completed_at=None)
        run.lifecycle_phase = "downstream" if all_done else "coding"
        run.coding_status = "completed" if all_done else "running"
        run.coding_completed_at = datetime.now(timezone.utc) if all_done else None
        await self._repository.append_events(run, [ExecutionEvent(stage="coding", agent="Developer" if review else "Repository Inspection", status="completed" if review else "review_required", message=f"Inspection {task_id}: findings {'reviewed by the developer' if review else 'saved from pinned repository context; human review required'}.").model_dump(mode="json")])
        return await self._reload(run.id)

    async def run_post_change_agents(
        self,
        run_id: uuid.UUID,
        *,
        github_account: GitHubAccount | None = None,
        execute_tests: bool = False,
        request_id: str | None = None,
    ) -> WorkflowRun:
        """Persist impact, test status, review, and documentation for a completed patch."""

        try:
            run = await self._repository.get_by_id_for_update(run_id)
        except WorkflowClaimBusy as error:
            raise WorkflowPostChangeError(
                "Another request is already updating this workflow.",
                code="WORKFLOW_BUSY",
                status_code=409,
            ) from error
        if run is None:
            raise WorkflowPostChangeError(
                "Workflow not found.", code="WORKFLOW_NOT_FOUND", status_code=404
            )

        await self._recover_expired_owner(run)
        if request_id:
            previous = await self._repository.get_attempt_by_request(run.id, "post_change", request_id)
            if previous is not None and previous.status == "completed":
                return await self._reload(run.id)

        existing = (run.context or {}).get("post_change")
        saved_result = PostChangeResult.model_validate(existing) if isinstance(existing, dict) else None
        if saved_result and saved_result.status == "completed" and (
            not execute_tests
            or (
                saved_result.testing is not None
                and bool(saved_result.testing.commands)
                and saved_result.testing.status != "failed"
            )
        ):
            return run
        legacy_coding_complete = run.lifecycle_phase is None and run.status == WorkflowStatus.COMPLETED.value
        rerun_completed_validation = run.status == AWAITING_PUBLICATION and bool(saved_result) and execute_tests
        if run.status not in {CODING_COMPLETE, VALIDATION_FAILED} and not legacy_coding_complete and not rerun_completed_validation:
            raise WorkflowPostChangeError("Complete every coding task before validation agents run.")

        try:
            ordered_tasks = dependency_ordered_tasks(list(run.tasks or []))
        except TestingWorkspaceError as error:
            raise WorkflowPostChangeError(
                str(error), code="TEST_WORKSPACE_INVALID", status_code=409
            ) from error
        changes = [
            item["code_change"]
            for item in ordered_tasks
            if item.get("status") == TaskStatus.COMPLETED.value
            and isinstance(item.get("code_change"), dict)
        ]
        incomplete_artifacts = []
        for item in run.tasks or []:
            if isinstance(item.get("code_change"), dict):
                continue
            findings = item.get("findings_artifact")
            if not isinstance(findings, dict) or findings.get("status") != "reviewed":
                incomplete_artifacts.append(item)
        if not changes:
            raise WorkflowPostChangeError(
                "At least one completed workflow task must have a validated code-change proposal."
            )
        if incomplete_artifacts:
            raise WorkflowPostChangeError(
                "Every completed workflow task must have a validated code-change proposal or reviewed repository findings."
            )

        binding_digest = hashlib.sha256(
            json.dumps({
                "run": str(run.id),
                "source": (run.context or {}).get("source_revision"),
                "tasks": (run.context or {}).get("task_snapshot_sha256"),
                "proposals": [proposal_digest(item) for item in changes],
                "execute_tests": execute_tests,
            }, sort_keys=True).encode()
        ).hexdigest()
        try:
            attempt = await self._claim_attempt(
                run, kind="post_change", task_id=None, request_id=request_id,
                binding_digest=binding_digest,
            )
        except WorkflowClaimBusy as error:
            raise WorkflowPostChangeError(str(error), code="WORKFLOW_BUSY", status_code=409) from error
        if attempt is None:
            return await self._reload(run.id)
        run.lifecycle_phase = "downstream"
        run.downstream_status = "running"
        retry_stage = saved_result.failed_stage if saved_result else None
        if retry_stage in {
            WorkflowStage.TESTING.value,
            WorkflowStage.REVIEW.value,
            WorkflowStage.DOCUMENTATION.value,
        }:
            running_stage = WorkflowStage(retry_stage)
        elif saved_result and saved_result.impact and execute_tests:
            running_stage = WorkflowStage.TESTING
        else:
            running_stage = WorkflowStage.IMPACT_ANALYSIS
        running_stages = transition_stage(run.stage_status, running_stage, StageStatus.RUNNING)
        await self._repository.save_result(
            run, status=WorkflowStatus.RUNNING.value,
            current_stage=running_stage.value, current_task_id=None,
            stage_status=running_stages, tasks=run.tasks or [],
            context=run.context or {}, errors=run.errors or [], completed_at=None,
        )
        await self._repository.append_events(run, [ExecutionEvent(
            stage=WorkflowStage.COORDINATOR.value,
            agent="Coordinator Agent", status="running",
            message="Post-change validation attempt claimed for execution.",
            data={"attempt_id": str(attempt.id)},
        ).model_dump(mode="json")])
        await self._repository.db.commit()

        context = dict(run.context or {})
        events: list[ExecutionEvent] = []
        impact = saved_result.impact if saved_result and saved_result.impact else ImpactAnalyzerAgent().analyze(
            changes, context.get("repository_understanding")
        )
        if not saved_result or not saved_result.impact:
            events.append(ExecutionEvent(
                stage=WorkflowStage.IMPACT_ANALYSIS.value,
                agent="Impact Analysis Agent",
                status="completed",
                message=f"Derived impact from {sum(len(change.get('files') or []) for change in changes)} validated file change(s).",
                data={"modified_modules": len(impact.modified_modules)},
            ))

        reuse_saved_testing = bool(
            saved_result and saved_result.testing
            and (
                not execute_tests
                or (saved_result.testing.commands and saved_result.testing.status != "failed")
            )
        )
        testing_agent = TestingAgent()
        if reuse_saved_testing:
            testing = saved_result.testing
        elif execute_tests and settings.TEST_RUNNER_ENABLED:
            if github_account is None:
                testing = testing_agent.analyze(
                    changes,
                    reason="Isolated execution requires the authenticated repository account to verify the pinned workspace.",
                )
            else:
                try:
                    workspace = await self._prepare_testing_workspace(
                        run, ordered_tasks, changes, github_account
                    )
                    runners: dict[str, DockerTestRunner] = {}
                    configured_profiles = (
                        ("python", python_runtime_profile, settings.TEST_RUNNER_IMAGE_DIGEST),
                        ("javascript", javascript_runtime_profile, settings.TEST_RUNNER_JAVASCRIPT_IMAGE_DIGEST),
                        ("typescript", typescript_runtime_profile, settings.TEST_RUNNER_TYPESCRIPT_IMAGE_DIGEST),
                        ("java", java_runtime_profile, settings.TEST_RUNNER_JAVA_IMAGE_DIGEST),
                        ("kotlin", kotlin_runtime_profile, settings.TEST_RUNNER_KOTLIN_IMAGE_DIGEST),
                        ("go", go_runtime_profile, settings.TEST_RUNNER_GO_IMAGE_DIGEST),
                        ("rust", rust_runtime_profile, settings.TEST_RUNNER_RUST_IMAGE_DIGEST),
                        ("c", c_runtime_profile, settings.TEST_RUNNER_C_IMAGE_DIGEST),
                        ("cpp", cpp_runtime_profile, settings.TEST_RUNNER_CPP_IMAGE_DIGEST),
                    )
                    for language, factory, digest in configured_profiles:
                        try:
                            runners[language] = DockerTestRunner(factory(digest))
                        except RuntimeProfileConfigurationError:
                            # The Testing Agent records unavailability only for detected languages.
                            continue
                    testing = await asyncio.to_thread(
                        testing_agent.execute,
                        changes,
                        runners,
                        workspace,
                    )
                except TestingWorkspaceError as error:
                    testing = TestingResult(
                        status="failed",
                        summary=str(error),
                        recommended_tests=["Repair or regenerate the saved proposal, then explicitly run Testing Agent again."],
                        commands=[],
                        coverage_percent=None,
                        coverage_tool=None,
                        regression_status="not_run",
                        execution_environment="Workspace preparation failed closed; no code was executed.",
                        execution_availability="available",
                        proposal_verification="failed",
                        limitations=["The proposed-code workspace did not match the approved pinned evidence."],
                    )
                except (GitHubConnectionError, GitHubRateLimitError, GitHubPermissionError, GitHubNotFoundError, GitHubValidationError):
                    testing = testing_agent.analyze(
                        changes,
                        reason="The pinned repository evidence could not be read, so the proposed-code workspace was not executed.",
                    )
        else:
            testing = testing_agent.analyze(changes)
            if execute_tests:
                testing = testing.model_copy(update={
                    "summary": "Isolated execution was requested but this deployment has TEST_RUNNER_ENABLED=false.",
                    "execution_environment": "No code executed; build and configure the approved Docker runner first.",
                })
        if not reuse_saved_testing:
            events.append(ExecutionEvent(
                stage=WorkflowStage.TESTING.value,
                agent="Testing Agent",
                status=("failed" if testing.status == "failed" else "completed" if testing.commands else "skipped"),
                message=testing.summary,
                data={"execution_status": testing.status},
            ))
        stage_status = transition_stage(run.stage_status, WorkflowStage.IMPACT_ANALYSIS, StageStatus.COMPLETED)
        stage_status = transition_stage(stage_status, WorkflowStage.TESTING, (
            StageStatus.FAILED.value if testing.status == "failed"
            else StageStatus.COMPLETED.value if testing.commands
            else StageStatus.SKIPPED.value
        ))
        persisted_tasks = []
        for task in run.tasks or []:
            saved_task = dict(task)
            if isinstance(saved_task.get("code_change"), dict):
                verification = dict(saved_task.get("verification") or {})
                verification["tests"] = testing.status
                verification["test_proposal_verification"] = testing.proposal_verification
                verification["test_workspace_digest"] = testing.workspace_digest
                verification["test_source_revision"] = testing.source_revision
                saved_task["verification"] = verification
            persisted_tasks.append(saved_task)
        client, unavailable = self._resolve_llm()
        if client is None:
            return await self._persist_post_change_failure(
                run,
                context,
                stage_status,
                events,
                impact=impact.model_dump(mode="json"),
                testing=testing.model_dump(mode="json"),
                message=f"Review Agent unavailable: {unavailable}",
                tasks=persisted_tasks,
                error_code="AI_PROVIDER_CONFIGURATION",
                error_retryable=False,
            )

        review = saved_result.review if saved_result else None
        if review is not None:
            stage_status = transition_stage(stage_status, WorkflowStage.REVIEW, StageStatus.COMPLETED)
        else:
            try:
                review = await ReviewAgent(client).review(
                    changes, impact.model_dump(mode="json")
                )
                stage_status = transition_stage(stage_status, WorkflowStage.REVIEW, StageStatus.COMPLETED)
                events.append(
                    ExecutionEvent(
                        stage=WorkflowStage.REVIEW.value,
                        agent="Review Agent",
                        status="completed",
                        message=f"Structured review completed with {len(review.findings)} finding(s).",
                        data={"model_used": review.model_used, "findings": len(review.findings)},
                    )
                )
            except LLMGenerationError as error:
                return await self._persist_post_change_failure(
                    run,
                    context,
                    stage_status,
                    events,
                    stage=WorkflowStage.REVIEW,
                    impact=impact.model_dump(mode="json"),
                    testing=testing.model_dump(mode="json"),
                    message=str(error),
                    tasks=persisted_tasks,
                    error_code=error.code,
                    error_retryable=error.retryable,
                    error_http_status=error.http_status,
                )

        documentation = saved_result.documentation if saved_result and reuse_saved_testing else None
        if documentation is None:
            try:
                documentation = await DocumentationAgent(client).generate(
                    issue={"number": run.issue.number, "title": run.issue.title},
                    changes=changes,
                    impact=impact.model_dump(mode="json"),
                    testing=testing.model_dump(mode="json"),
                    review=review.model_dump(mode="json"),
                )
            except LLMGenerationError as error:
                return await self._persist_post_change_failure(
                    run,
                    context,
                    stage_status,
                    events,
                    stage=WorkflowStage.DOCUMENTATION,
                    impact=impact.model_dump(mode="json"),
                    testing=testing.model_dump(mode="json"),
                    review=review.model_dump(mode="json"),
                    message=str(error),
                    tasks=persisted_tasks,
                    error_code=error.code,
                    error_retryable=error.retryable,
                    error_http_status=error.http_status,
                )

        stage_status = transition_stage(stage_status, WorkflowStage.DOCUMENTATION, StageStatus.COMPLETED)
        if not saved_result or documentation != saved_result.documentation:
            events.append(
                ExecutionEvent(
                    stage=WorkflowStage.DOCUMENTATION.value,
                    agent="Documentation Agent",
                    status="completed",
                    message="Prepared an editable documentation preview; nothing was published.",
                    data={"model_used": documentation.model_used, "publication_status": "preview_only"},
                )
            )
        result = PostChangeResult(
            status="completed",
            impact=impact,
            testing=testing,
            review=review,
            documentation=documentation,
        )
        try:
            run, attempt = await self._reacquire_attempt(run_id)
        except WorkflowClaimBusy as error:
            raise WorkflowPostChangeError(
                str(error), code="POST_CHANGE_SUPERSEDED", status_code=409
            ) from error
        context = dict(run.context or {})
        context["post_change"] = result.model_dump(mode="json")
        self._finish_attempt(attempt, "completed")
        await self._repository.append_events(
            run, [event.model_dump(mode="json") for event in events]
        )
        await self._repository.save_result(
            run,
            status=AWAITING_PUBLICATION,
            current_stage=WorkflowStage.DOCUMENTATION.value,
            current_task_id=None,
            stage_status=stage_status,
            tasks=persisted_tasks,
            context=context,
            errors=[item for item in (run.errors or []) if not item.startswith("post_change:")],
            completed_at=None,
        )
        run.lifecycle_phase = "publication"
        run.downstream_status = "completed"
        run.downstream_completed_at = datetime.now(timezone.utc)
        run.publication_status = "pending"
        return await self._reload(run.id)

    async def _prepare_testing_workspace(
        self,
        run: WorkflowRun,
        ordered_tasks: list[dict],
        changes: list[dict],
        github_account: GitHubAccount,
    ):
        context = run.context or {}
        source_revision = context.get("source_revision")
        saved_snapshot = context.get("task_snapshot_sha256")
        if not isinstance(saved_snapshot, str) or not hmac.compare_digest(
            saved_snapshot, task_snapshot_digest(list(run.tasks or []))
        ):
            raise TestingWorkspaceError("The saved task snapshot no longer matches the approved workflow.")
        if not isinstance(source_revision, str):
            raise TestingWorkspaceError("The workflow has no pinned source revision.")

        proposal_tasks = [task for task in ordered_tasks if isinstance(task.get("code_change"), dict)]
        authorized_paths = {
            str(path)
            for task in proposal_tasks
            for path in (task.get("related_files") or [])
        }
        authorized_paths.update(
            str(item.get("path"))
            for change in changes
            for item in (change.get("files") or [])
            if item.get("path")
        )
        if not authorized_paths or len(authorized_paths) > 20:
            raise TestingWorkspaceError("The approved test workspace is empty or exceeds the 20-file limit.")

        expected_digests: dict[str, str] = {}
        first_actions: dict[str, str] = {}
        for task in proposal_tasks:
            verification = task.get("verification") or {}
            if verification.get("source_revision") != source_revision:
                raise TestingWorkspaceError(
                    f"Task {task.get('id')} is not bound to this workflow source revision."
                )
            digest = verification.get("proposal_sha256")
            if not isinstance(digest, str):
                raise TestingWorkspaceError(
                    f"Task {task.get('id')} predates proposal-digest verification and must be regenerated before execution."
                )
            expected_digests[str(task.get("id"))] = digest
            for item in (task.get("code_change") or {}).get("files", []):
                if item.get("path") and item["path"] not in first_actions:
                    first_actions[str(item["path"])] = str(item.get("action"))

        client = GitHubAccountClientService.create_client(github_account)
        pinned_files: dict[str, str] = {}
        try:
            fetcher = RepositoryContentFetcher(client)
            for path in sorted(authorized_paths):
                if first_actions.get(path) == "create":
                    try:
                        await fetcher.get_file(
                            run.repository.owner,
                            run.repository.name,
                            path,
                            source_revision,
                            max_bytes=40 * 1024,
                        )
                    except GitHubNotFoundError:
                        continue
                    raise TestingWorkspaceError(
                        f"Created path '{path}' already exists at the pinned repository revision."
                    )
                fetched = await fetcher.get_file(
                    run.repository.owner,
                    run.repository.name,
                    path,
                    source_revision,
                    max_bytes=40 * 1024,
                )
                if fetched.text is None:
                    raise TestingWorkspaceError(
                        f"Approved file '{path}' has no bounded UTF-8 text at the pinned revision."
                    )
                pinned_files[path] = fetched.text
        finally:
            try:
                await client.close()
            except Exception:
                pass

        return materialize_testing_workspace(
            changes,
            pinned_files=pinned_files,
            authorized_paths=authorized_paths,
            expected_digests=expected_digests,
            dependencies_by_task={
                str(task.get("id")): dependency_task_ids(ordered_tasks, task)
                for task in proposal_tasks
            },
            source_revision=source_revision,
        )

    async def _persist_post_change_failure(
        self,
        run: WorkflowRun,
        context: dict,
        stage_status: dict[str, str],
        events: list[ExecutionEvent],
        *,
        stage: WorkflowStage = WorkflowStage.REVIEW,
        impact: dict,
        testing: dict,
        review: dict | None = None,
        message: str,
        tasks: list[dict] | None = None,
        error_code: str = "AI_GENERATION_FAILED",
        error_retryable: bool = True,
        error_http_status: int | None = None,
    ) -> WorkflowRun:
        if self._attempt_id is not None:
            try:
                run, attempt = await self._reacquire_attempt(run.id)
            except WorkflowClaimBusy:
                return await self._reload(run.id)
            self._finish_attempt(attempt, "failed", error_code)
            context = dict(run.context or {})
            stage_status = {**(run.stage_status or {}), **stage_status}
        stage_status = transition_stage(stage_status, stage, StageStatus.FAILED)
        agent = "Documentation Agent" if stage == WorkflowStage.DOCUMENTATION else "Review Agent"
        safe_message = message or f"{agent} failed safely."
        events.append(
            ExecutionEvent(
                stage=stage.value,
                agent=agent,
                status="failed",
                message=safe_message,
                data={
                    "error_code": error_code,
                    "retryable": error_retryable,
                    "http_status": error_http_status,
                },
            )
        )
        context["post_change"] = PostChangeResult(
            status="failed",
            impact=impact,
            testing=testing,
            review=review,
            error=safe_message,
            error_code=error_code,
            error_retryable=error_retryable,
            error_http_status=error_http_status,
            failed_stage=stage.value,
        ).model_dump(mode="json")
        await self._repository.append_events(
            run, [event.model_dump(mode="json") for event in events]
        )
        await self._repository.save_result(
            run,
            status=VALIDATION_FAILED,
            current_stage=stage.value,
            current_task_id=None,
            stage_status=stage_status,
            tasks=tasks if tasks is not None else run.tasks,
            context=context,
            errors=[item for item in (run.errors or []) if not item.startswith("post_change:")]
            + [f"post_change: {safe_message}"],
            completed_at=run.completed_at,
        )
        run.lifecycle_phase = "downstream"
        run.downstream_status = "failed"
        return await self._reload(run.id)

    async def record_task_rejection(self, run_id, task_id, github_account, code: str) -> None:
        """Retain safe pre-claim diagnostics without turning a rejection into execution."""
        if code not in {
            "WORKFLOW_PLAN_STALE", "WORKFLOW_TASK_SNAPSHOT_INVALID",
            "TASK_SCOPE_UNVERIFIED", "SOURCE_REVISION_MISSING",
        }:
            return
        try:
            run = await self._repository.get_by_id_for_update(run_id)
        except WorkflowClaimBusy:
            return
        if run is None or run.repository.github_account_id != github_account.id or run.status != "ready_for_execution":
            return
        tasks = [dict(item) for item in run.tasks]
        target = next((item for item in tasks if item.get("id") == task_id), None)
        if target is None or target.get("status") not in {"ready", "failed"} or target.get("code_change"):
            return
        detail = diagnostic(code, phase="preflight", retryable=False, blocked=True)
        target["diagnostic"] = detail
        target["status"] = TaskStatus.PENDING.value
        stages = transition_stage(run.stage_status, WorkflowStage.CODING, StageStatus.BLOCKED)
        await self._repository.save_result(
            run, status=run.status, current_stage=run.current_stage, current_task_id=task_id,
            stage_status=stages, tasks=tasks, context=run.context or {}, errors=run.errors or [], completed_at=run.completed_at,
        )
        await self._repository.append_events(run, [ExecutionEvent(
            stage="coding", agent="Coding Agent", status="rejected",
            message=f"[{code}] {detail['message']}", data={"task_id": task_id, **detail},
        ).model_dump(mode="json")])

    async def _fail_task(
        self, run: WorkflowRun, task_id: str, branch: dict | None = None,
        *, code: str = "CODING_EXECUTION_FAILED", phase: str = "execution", retryable: bool = True, blocked: bool = False, http_status: int | None = None,
    ) -> WorkflowRun:
        if self._attempt_id is not None:
            try:
                run, attempt = await self._reacquire_attempt(run.id)
            except WorkflowClaimBusy:
                return await self._reload(run.id)
            self._finish_attempt(attempt, "failed", code)
        detail = diagnostic(code, phase=phase, retryable=retryable, blocked=blocked, http_status=http_status)
        message = f"[{detail['code']}] {detail['message']}"
        tasks = [dict(item) for item in (run.tasks or [])]
        for item in tasks:
            if item.get("id") == task_id:
                item["status"] = TaskStatus.PENDING.value if blocked else TaskStatus.FAILED.value
                item["diagnostic"] = detail
                if branch:
                    item["branch"] = branch
                break
        stage_status = transition_stage(
            run.stage_status,
            WorkflowStage.CODING,
            StageStatus.BLOCKED if blocked else StageStatus.FAILED,
        )
        await self._repository.append_events(run, [ExecutionEvent(
            stage=WorkflowStage.CODING.value, agent="Coding Agent", status="blocked" if blocked else "failed",
            message=message, data={"task_id": task_id, **detail},
        ).model_dump(mode="json")])
        await self._repository.save_result(
            run, status=WorkflowStatus.READY_FOR_EXECUTION.value,
            current_stage=WorkflowStage.CODING.value, current_task_id=task_id,
            stage_status=stage_status, tasks=tasks, context=run.context or {},
            errors=[error for error in (run.errors or []) if not error.startswith(f"{task_id}:")] + [f"{task_id}: {message}"],
            completed_at=None,
        )
        run.lifecycle_phase = "coding"
        run.coding_status = "failed"
        return await self._reload(run.id)

    async def _reload(self, run_id: uuid.UUID) -> WorkflowRun:
        run = await self._repository.get_by_id(run_id)
        assert run is not None
        return run

    async def _fail(self, run: WorkflowRun, message: str) -> WorkflowRun:
        await self._repository.append_events(
            run,
            [
                ExecutionEvent(
                    stage=WorkflowStage.COORDINATOR.value,
                    agent="Coordinator Agent",
                    status="failed",
                    message=message,
                ).model_dump(mode="json")
            ],
        )
        await self._repository.save_result(
            run,
            status=WorkflowStatus.FAILED.value,
            current_stage=run.current_stage,
            current_task_id=None,
            stage_status=run.stage_status or {},
            tasks=[],
            context=run.context or {},
            errors=[message],
            completed_at=datetime.now(timezone.utc),
        )
        run.lifecycle_phase = "failed"
        run.coding_status = "failed"
        return await self._reload(run.id)

    @staticmethod
    def _build_state(
        run, repository, issue, plan, analysis, *,
        source_branch: str | None = None, source_revision: str | None = None,
    ):
        analysis_result = (
            IssueAnalysisResult(
                problem_summary=analysis.problem_summary or "",
                possible_cause=analysis.possible_cause or "",
                severity=analysis.severity or "medium",
                affected_areas=analysis.affected_areas or [],
                recommendations=analysis.recommendations or [],
                confidence=analysis.confidence or 0.0,
            )
            if analysis is not None
            else None
        )

        plan_result = EngineeringPlanResult.model_validate(
            {
                "summary": plan.summary or "",
                "approach": plan.approach or "",
                "tasks": plan.tasks,
                "testing_strategy": plan.testing_strategy or [],
                "review_details": plan.review_details,
            }
        )

        values = dict(
            run_id=str(run.id),
            repository=RepositoryContext(
                owner=repository.owner,
                name=repository.name,
                full_name=repository.full_name,
                description=repository.description,
                language=repository.language,
                default_branch=source_branch or repository.default_branch,
            ),
            issue={
                "number": issue.number,
                "title": issue.title,
                "labels": issue.labels or [],
                "body": (issue.body or "")[:6000],
            },
            plan=plan_result,
            plan_status=plan.status,
            approval_status=plan.approval_status,
            source_revision=source_revision,
        )

        if analysis_result is not None:
            values["analysis"] = analysis_result

        return initial_state(**values)
