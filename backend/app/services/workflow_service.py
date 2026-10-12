from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from ai.agents.coding_agent import CodingAgent, PatchValidator
from ai.agents.engineering_planner.schemas import EngineeringPlanResult
from ai.agents.issue_analyzer.schemas import IssueAnalysisResult
from ai.context.issue_context import RepositoryContext
from ai.llm.base import LLMClient
from ai.llm.mock_client import MockLLMClient
from ai.graph.devpilot_graph import (
    GraphDependencies,
    build_devpilot_graph,
    initial_state,
)
from ai.graph.state import (
    DevPilotState,
    ExecutableTask,
    ExecutionEvent,
    StageStatus,
    TaskStatus,
    WorkflowStage,
    WorkflowStatus,
)
from ai.memory.context_manager import ContextManager
from github.branches import BranchManager
from github.repositories.contents import RepositoryContentFetcher
from app.models.engineering_plan import EngineeringPlan, EngineeringPlanStatus, PlanApprovalStatus
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.issue_analysis import IssueAnalysis
from app.models.repository import Repository
from app.models.workflow import WorkflowRun
from app.repositories.workflow_repository import WorkflowRepository
from app.services.github_account_client_service import GitHubAccountClientService
from app.services.github_repository_reader import GitHubRepositorySource
from app.services.llm_client_factory import get_llm_client
from app.services.engineering_plan_service import EngineeringPlanService, EngineeringPlanApprovalError

CANCELLABLE = (WorkflowStatus.RUNNING.value, WorkflowStatus.READY_FOR_EXECUTION.value)


class WorkflowStartError(Exception):
    """The workflow can't be started (e.g. plan not approved)."""


class WorkflowCancelError(Exception):
    """The run is already finished and can't be cancelled."""


class WorkflowService:
    """Starts, runs and reads LangGraph workflow runs."""

    def __init__(self, db: AsyncSession, llm_client: LLMClient | None = None) -> None:
        self._repository = WorkflowRepository(db)
        self._llm_client = llm_client  # explicit client (tests); else configured one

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
        except Exception as error:
            return None, f"AI provider could not be initialised ({error})."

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

        # Double-click safe: reuse the open run for this plan.
        open_run = await self._repository.get_open_run_for_plan(plan.id)

        if open_run is not None:
            return await self._reload(open_run.id)

        run = await self._repository.create(
            repository_id=repository.id, issue_id=issue.id, plan_id=plan.id
        )

        try:
            state = self._build_state(run, repository, issue, plan, analysis)
        except Exception as error:  # corrupt stored plan/analysis
            return await self._fail(run, f"Could not load the plan: {error}")

        llm_client, unavailable_reason = self._resolve_llm()

        try:
            source = GitHubRepositorySource(
                GitHubAccountClientService.create_client(github_account)
            )
        except Exception as error:  # e.g. missing/invalid GitHub credentials
            return await self._fail(run, f"Could not connect to GitHub: {error}")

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

        await self._repository.append_events(
            run, [event.model_dump(mode="json") for event in final.get("events", [])]
        )
        await self._repository.save_result(
            run,
            status=status,
            current_stage=final.get("current_stage"),
            current_task_id=final.get("current_task_id"),
            stage_status=final.get("stage_status", {}),
            tasks=[task.model_dump(mode="json") for task in final.get("tasks", [])],
            context=ContextManager().snapshot(final),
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
        if run.status not in CANCELLABLE:
            raise WorkflowCancelError("This workflow has already finished.")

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
            stage_status=run.stage_status,
            tasks=run.tasks,
            context=run.context,
            errors=run.errors,
            completed_at=datetime.now(timezone.utc),
        )
        return await self._reload(run.id)

    async def _reload(self, run_id: uuid.UUID) -> WorkflowRun:
        run = await self._repository.get_by_id(run_id)
        assert run is not None
        return run

    async def execute_task(
        self,
        run_id: uuid.UUID,
        task_id: str,
        github_account: GitHubAccount,
    ) -> WorkflowRun:
        """Executes the Coding Agent for a single task within an isolated branch."""
        run = await self.get_run(run_id)
        if run is None:
            raise WorkflowStartError("Workflow not found.")

        if run.status not in (WorkflowStatus.READY_FOR_EXECUTION.value, WorkflowStatus.RUNNING.value):
            raise WorkflowStartError(f"Workflow cannot execute tasks in '{run.status}' state.")

        tasks = list(run.tasks or [])
        task_idx = next((i for i, t in enumerate(tasks) if t.get("id") == task_id), None)
        if task_idx is None:
            raise WorkflowStartError(f"Task '{task_id}' not found in this workflow run.")

        target_task = dict(tasks[task_idx])
        target_task["status"] = TaskStatus.IN_PROGRESS.value
        tasks[task_idx] = target_task

        stage_status = dict(run.stage_status or {})
        stage_status[WorkflowStage.CODING.value] = StageStatus.RUNNING.value

        await self._repository.append_events(
            run,
            [
                ExecutionEvent(
                    stage=WorkflowStage.CODING.value,
                    agent="Coordinator Agent",
                    status="running",
                    message=f"Dispatching task {task_id} to Coding Agent.",
                    data={"task_id": task_id},
                ).model_dump(mode="json")
            ],
        )
        await self._repository.save_result(
            run,
            status=WorkflowStatus.RUNNING.value,
            current_stage=WorkflowStage.CODING.value,
            current_task_id=task_id,
            stage_status=stage_status,
            tasks=tasks,
            context=run.context or {},
            errors=run.errors or [],
            completed_at=None,
        )

        # 1. Establish isolated branch via GitHubClient
        try:
            client = GitHubAccountClientService.create_client(github_account)
        except Exception as error:
            return await self._fail_task(run, task_id, f"Could not connect to GitHub: {error}")

        branch_mgr = BranchManager(client)
        try:
            branch_info = await branch_mgr.ensure_isolated_branch(
                owner=run.repository.owner,
                repo=run.repository.name,
                issue_number=run.issue.number,
                task_id=task_id,
                base_branch=run.repository.default_branch or "main",
            )
        except Exception as error:
            return await self._fail_task(run, task_id, f"Branch isolation failed: {error}")

        base_ref = branch_info.get("base_branch") or run.repository.default_branch or "main"

        # 2. Fetch contents for task's related files
        content_fetcher = RepositoryContentFetcher(client)
        file_contents: dict[str, str] = {}
        for rel_path in target_task.get("related_files", []):
            try:
                fetched = await content_fetcher.get_file(
                    owner=run.repository.owner,
                    repo=run.repository.name,
                    path=rel_path,
                    ref=base_ref,
                    max_bytes=40000,
                )
                if fetched.text is not None:
                    file_contents[rel_path] = fetched.text
            except Exception:
                pass

        # 3. Formulate bounded coding context
        context_mgr = ContextManager()
        state = DevPilotState(
            repository=RepositoryContext(
                owner=run.repository.owner,
                name=run.repository.name,
                full_name=run.repository.full_name,
                description=run.repository.description,
                language=run.repository.language,
                default_branch=run.repository.default_branch,
            ),
            issue={"number": run.issue.number, "title": run.issue.title},
            tasks=[ExecutableTask.model_validate(t) for t in tasks],
            current_task_id=task_id,
            file_contents=file_contents,
        )
        task_context = context_mgr.for_stage(WorkflowStage.CODING, state, task_id)
        for f in task_context.get("files", []):
            if f.get("path") in file_contents:
                f["content"] = file_contents[f["path"]]

        # 4. Resolve LLM
        llm_client, unavailable_reason = self._resolve_llm()
        if llm_client is None:
            return await self._fail_task(run, task_id, f"AI provider unavailable: {unavailable_reason}")

        # 5. Generate Code Change
        coding_agent = CodingAgent(llm_client)
        try:
            code_change = await coding_agent.generate_code_change(task_context)
        except Exception as error:
            return await self._fail_task(run, task_id, f"Coding Agent failed: {error}")

        # 6. Validate Patch
        validator = PatchValidator()
        val_result = validator.validate_code_change(
            code_change,
            allowed_files=target_task.get("related_files", []),
            task_authorized_files=target_task.get("related_files", []),
        )

        if not val_result.is_valid:
            return await self._fail_task(
                run, task_id, f"Patch validation failed: {'; '.join(val_result.errors)}"
            )

        # 7. Success: persist results and update statuses
        target_task["status"] = TaskStatus.COMPLETED.value
        target_task["branch"] = branch_info["name"]
        target_task["code_change"] = code_change.model_dump(mode="json")
        tasks[task_idx] = target_task

        stage_status[WorkflowStage.CODING.value] = StageStatus.COMPLETED.value
        context = dict(run.context or {})
        code_changes = dict(context.get("code_changes", {}))
        code_changes[task_id] = code_change.model_dump(mode="json")
        context["code_changes"] = code_changes

        await self._repository.append_events(
            run,
            [
                ExecutionEvent(
                    stage=WorkflowStage.CODING.value,
                    agent="Coding Agent",
                    status="completed",
                    message=(
                        f"Coding Agent generated valid code change for task {task_id} "
                        f"on branch {branch_info['name']} ({len(code_change.files)} file(s) modified)."
                    ),
                    data={
                        "task_id": task_id,
                        "branch": branch_info["name"],
                        "files": [f.path for f in code_change.files],
                        "summary": code_change.summary,
                    },
                ).model_dump(mode="json")
            ],
        )

        all_completed = all(t.get("status") == "completed" for t in tasks)
        new_status = (
            WorkflowStatus.READY_FOR_EXECUTION.value
            if not all_completed
            else "completed"
        )

        next_task = next((t for t in tasks if t.get("status") in ("pending", "ready")), None)
        active_task_id = next_task["id"] if next_task else None

        await self._repository.save_result(
            run,
            status=new_status,
            current_stage=WorkflowStage.CODING.value,
            current_task_id=active_task_id,
            stage_status=stage_status,
            tasks=tasks,
            context=context,
            errors=run.errors or [],
            completed_at=datetime.now(timezone.utc) if all_completed else None,
        )

        return await self._reload(run.id)

    async def _fail_task(self, run: WorkflowRun, task_id: str, message: str) -> WorkflowRun:
        tasks = list(run.tasks or [])
        for t in tasks:
            if t.get("id") == task_id:
                t["status"] = TaskStatus.FAILED.value
                break

        stage_status = dict(run.stage_status or {})
        stage_status[WorkflowStage.CODING.value] = StageStatus.FAILED.value

        await self._repository.append_events(
            run,
            [
                ExecutionEvent(
                    stage=WorkflowStage.CODING.value,
                    agent="Coding Agent",
                    status="failed",
                    message=message,
                    data={"task_id": task_id},
                ).model_dump(mode="json")
            ],
        )
        await self._repository.save_result(
            run,
            status=WorkflowStatus.READY_FOR_EXECUTION.value,
            current_stage=WorkflowStage.CODING.value,
            current_task_id=task_id,
            stage_status=stage_status,
            tasks=tasks,
            context=run.context or {},
            errors=list(run.errors or []) + [f"{task_id}: {message}"],
            completed_at=None,
        )
        return await self._reload(run.id)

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
            context={},
            errors=[message],
            completed_at=datetime.now(timezone.utc),
        )
        return await self._reload(run.id)

    @staticmethod
    def _build_state(run, repository, issue, plan, analysis):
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
                default_branch=repository.default_branch,
            ),
            issue={
                "number": issue.number,
                "title": issue.title,
                "labels": issue.labels or [],
            },
            plan=plan_result,
            plan_status=plan.status,
            approval_status=plan.approval_status,
        )

        if analysis_result is not None:
            values["analysis"] = analysis_result

        return initial_state(**values)
