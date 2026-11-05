from __future__ import annotations

import copy
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.orm.attributes import flag_modified

from app.models.repository import Repository
from app.models.workflow import WorkflowEvent, WorkflowExecutionAttempt, WorkflowRun

OPEN_STATUSES = (
    "running", "ready_for_execution", "coding_complete",
    "validation_failed", "awaiting_publication",
)


class WorkflowClaimBusy(Exception):
    pass


class WorkflowRepository:
    """Database operations for WorkflowRun / WorkflowEvent."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    @staticmethod
    def _with_relations():
        return (
            selectinload(WorkflowRun.events),
            selectinload(WorkflowRun.issue),
            selectinload(WorkflowRun.repository),
            selectinload(WorkflowRun.publication),
        )

    async def create(
        self,
        *,
        repository_id: uuid.UUID,
        issue_id: uuid.UUID,
        plan_id: uuid.UUID,
    ) -> WorkflowRun:
        run = WorkflowRun(
            repository_id=repository_id,
            issue_id=issue_id,
            plan_id=plan_id,
            status="running",
            lifecycle_phase="coding",
            coding_status="running",
            downstream_status="pending",
            publication_status="pending",
            stage_status={},
            tasks=[],
            context={},
            errors=[],
        )
        self.db.add(run)
        await self.db.flush()
        return run

    async def get_by_id(self, run_id: uuid.UUID) -> WorkflowRun | None:
        result = await self.db.execute(
            select(WorkflowRun)
            .where(WorkflowRun.id == run_id)
            .options(*self._with_relations())
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def get_by_id_for_update(self, run_id: uuid.UUID) -> WorkflowRun | None:
        try:
            async with self.db.begin_nested():
                await self.db.execute(text("SET LOCAL lock_timeout = '5s'"))
                result = await self.db.execute(
                    select(WorkflowRun)
                    .where(WorkflowRun.id == run_id)
                    .with_for_update()
                    .options(*self._with_relations())
                    .execution_options(populate_existing=True)
                )
                return result.scalar_one_or_none()
        except DBAPIError as error:
            if getattr(error.orig, "sqlstate", None) == "55P03":
                raise WorkflowClaimBusy("Another request is already executing this workflow task.") from error
            raise

    async def get_active_attempt_for_update(
        self, run_id: uuid.UUID
    ) -> WorkflowExecutionAttempt | None:
        result = await self.db.execute(
            select(WorkflowExecutionAttempt)
            .where(
                WorkflowExecutionAttempt.run_id == run_id,
                WorkflowExecutionAttempt.active_key == "active",
            )
            .with_for_update()
        )
        return result.scalar_one_or_none()

    async def get_attempt_for_update(
        self, attempt_id: uuid.UUID
    ) -> WorkflowExecutionAttempt | None:
        result = await self.db.execute(
            select(WorkflowExecutionAttempt)
            .where(WorkflowExecutionAttempt.id == attempt_id)
            .with_for_update()
        )
        return result.scalar_one_or_none()

    async def get_attempt_by_request(
        self, run_id: uuid.UUID, kind: str, request_id: str
    ) -> WorkflowExecutionAttempt | None:
        result = await self.db.execute(
            select(WorkflowExecutionAttempt).where(
                WorkflowExecutionAttempt.run_id == run_id,
                WorkflowExecutionAttempt.kind == kind,
                WorkflowExecutionAttempt.request_id == request_id,
            )
        )
        return result.scalar_one_or_none()

    async def create_attempt(self, **values: Any) -> WorkflowExecutionAttempt:
        attempt = WorkflowExecutionAttempt(**values)
        self.db.add(attempt)
        try:
            await self.db.flush()
        except IntegrityError as error:
            raise WorkflowClaimBusy("Another request already owns workflow execution.") from error
        return attempt

    async def get_open_run_for_plan(self, plan_id: uuid.UUID) -> WorkflowRun | None:
        result = await self.db.execute(
            select(WorkflowRun)
            .where(
                WorkflowRun.plan_id == plan_id,
                WorkflowRun.status.in_(OPEN_STATUSES),
            )
            .order_by(WorkflowRun.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def lock_plan_start(self, plan_id: uuid.UUID) -> None:
        # Transaction-scoped: concurrent starts wait until the first run commits,
        # then observe that saved run. No new table or destructive migration.
        from app.models.engineering_plan import EngineeringPlan
        await self.db.execute(select(EngineeringPlan.id).where(
            EngineeringPlan.id == plan_id
        ).with_for_update())

    async def get_start_request(self, plan_id: uuid.UUID, request_id: str) -> WorkflowRun | None:
        result = await self.db.execute(select(WorkflowRun).where(
            WorkflowRun.plan_id == plan_id,
            WorkflowRun.context["start_request_id"].astext == request_id,
        ).options(*self._with_relations()).limit(1))
        return result.scalar_one_or_none()

    async def list_for_account(
        self,
        github_account_id: uuid.UUID,
        *,
        issue_id: uuid.UUID | None = None,
        limit: int = 50,
    ) -> list[WorkflowRun]:
        query = (
            select(WorkflowRun)
            .join(Repository, Repository.id == WorkflowRun.repository_id)
            .where(Repository.github_account_id == github_account_id)
            .options(*self._with_relations())
            .order_by(WorkflowRun.created_at.desc())
            .limit(limit)
        )

        if issue_id is not None:
            query = query.where(WorkflowRun.issue_id == issue_id)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def append_events(
        self,
        run: WorkflowRun,
        events: list[dict[str, Any]],
    ) -> None:
        """Add timeline events after the run's existing ones."""

        existing = await self.db.execute(
            select(WorkflowEvent.sequence).where(WorkflowEvent.run_id == run.id)
        )
        next_sequence = max(existing.scalars().all(), default=0) + 1

        for offset, event in enumerate(events):
            self.db.add(
                WorkflowEvent(
                    run_id=run.id,
                    sequence=next_sequence + offset,
                    event_key=event.get("event_key"),
                    stage=event["stage"],
                    agent=event["agent"],
                    status=event["status"],
                    message=event["message"],
                    data=event.get("data", {}),
                    created_at=datetime.fromisoformat(event["at"]),
                )
            )

        await self.db.flush()

    async def append_event_once(
        self,
        run: WorkflowRun,
        *,
        event_key: str,
        event: dict[str, Any],
    ) -> bool:
        """Append one replay-safe event while the workflow transaction is locked."""

        existing = await self.db.execute(
            select(WorkflowEvent.id).where(
                WorkflowEvent.run_id == run.id,
                WorkflowEvent.event_key == event_key,
            )
        )
        if existing.scalar_one_or_none() is not None:
            return False
        await self.append_events(run, [{**event, "event_key": event_key}])
        return True

    async def save_result(
        self,
        run: WorkflowRun,
        *,
        status: str,
        current_stage: str | None,
        current_task_id: str | None,
        stage_status: dict[str, str],
        tasks: list[dict[str, Any]],
        context: dict[str, Any],
        errors: list[str],
        completed_at: datetime | None,
    ) -> WorkflowRun:
        run.status = status
        run.current_stage = current_stage
        run.current_task_id = current_task_id
        run.stage_status = copy.deepcopy(stage_status)
        run.tasks = copy.deepcopy(tasks)
        run.context = copy.deepcopy(context)
        run.errors = list(errors)
        run.completed_at = completed_at
        for field in ("stage_status", "tasks", "context", "errors"):
            flag_modified(run, field)
        await self.db.flush()
        return run
