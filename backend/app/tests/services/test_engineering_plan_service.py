import pytest
from uuid import uuid4
from unittest.mock import patch
from sqlalchemy import select

from ai.llm.base import LLMClient, LLMGenerationError
from app.tests.plan_fixtures import REVIEW_DETAILS
from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.issue_analysis import AnalysisStatus, IssueAnalysis
from app.models.engineering_plan import EngineeringPlanDecision, EngineeringPlanStatus, PlanApprovalStatus
from app.models.repository import Repository
from app.models.user import User
from app.services.engineering_plan_service import (
    EngineeringPlanApprovalError,
    EngineeringPlanService,
)


class _FakeLLMClient(LLMClient):
    def __init__(self, result=None, error=None):
        self._result = result
        self._error = error
        self.calls = 0
        self.user_prompts = []

    @property
    def model_name(self) -> str:
        return "fake-model"

    async def generate_structured(self, *, system_prompt, user_prompt, response_model):
        self.calls += 1
        self.user_prompts.append(user_prompt)
        if self._error is not None:
            raise self._error
        return response_model.model_validate(self._result)


_VALID_PLAN_PAYLOAD = {
    "review_details": REVIEW_DETAILS,
    "summary": "Fix it.",
    "approach": "Stream instead of buffering.",
    "tasks": [
        {
            "id": "T1",
            "title": "Do the fix",
            "description": "Details.",
            "type": "backend",
            "priority": "high",
            "dependencies": [],
            "estimated_complexity": "medium",
            "proposed_files": ["src/upload.py"],
        }
    ],
    "testing_strategy": ["Save a large file."],
}


async def _create_repo_issue_and_analysis(db):
    user = User(
        email=f"plan-service-test-{uuid4()}@example.com",
        username=f"plan_service_test_{uuid4().hex[:8]}",
    )
    db.add(user)
    await db.flush()

    github_account = GitHubAccount(
        user_id=user.id,
        github_id=uuid4().int % 2_000_000_000,
        github_username=f"github_plan_service_{uuid4().hex[:8]}",
        access_token=f"test-token-{uuid4()}",
        avatar_url="https://github.com/test.png",
    )
    db.add(github_account)
    await db.flush()

    repository = Repository(
        github_account_id=github_account.id,
        github_id=uuid4().int % 2_000_000_000,
        name=f"test-repo-{uuid4().hex[:8]}",
        full_name=f"test-user/test-repo-{uuid4().hex[:8]}",
        owner="test-user",
        visibility="private",
        default_branch="main",
        html_url="https://github.com/test-user/test-repo",
        description="A test repository",
        language="Python",
    )
    db.add(repository)
    await db.flush()

    issue = Issue(
        repository_id=repository.id,
        github_id=uuid4().int % 2_000_000_000,
        number=5,
        title="Something broke",
        body="It broke.",
        state="open",
        html_url="https://github.com/test-user/test-repo/issues/5",
        labels=["bug"],
    )
    db.add(issue)
    await db.flush()

    analysis = IssueAnalysis(
        issue_id=issue.id,
        status=AnalysisStatus.COMPLETED.value,
        model_used="mock",
        problem_summary="Buffer overflow.",
        possible_cause="Hardcoded buffer.",
        severity="high",
        affected_areas=["file-save"],
        recommendations=["Stream writes."],
    )
    db.add(analysis)
    await db.flush()

    return repository, issue, analysis


@pytest.mark.asyncio
async def test_generate_plan_persists_a_completed_plan():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis = (
                await _create_repo_issue_and_analysis(db)
            )

            fake_client = _FakeLLMClient(result=_VALID_PLAN_PAYLOAD)
            analysis.reusable_knowledge = [{
                "knowledge_id": str(uuid4()), "evidence_digest": "a" * 64,
                "issue": {"title": "Prior reviewed issue"},
                "solution_summary": "Validate current input before processing.",
                "lessons": [], "source_alignment": "same_branch",
                "trust_label": "untrusted_supplemental",
            }]
            service = EngineeringPlanService(db, llm_client=fake_client)

            plan = await service.generate_plan(repository, issue, analysis)

            assert plan.issue_id == issue.id
            assert plan.analysis_id == analysis.id
            assert plan.status == EngineeringPlanStatus.COMPLETED.value
            assert plan.model_used == "fake-model"
            assert plan.summary == "Fix it."
            assert len(plan.tasks) == 1
            assert plan.tasks[0]["id"] == "T1"
            assert plan.tasks[0]["proposed_files"] == ["src/upload.py"]
            assert plan.review_details["required_files"][0]["action"] == "modify"
            assert "Selected Reusable Knowledge" in fake_client.user_prompts[0]
            assert "untrusted" in fake_client.user_prompts[0].lower()

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_generate_plan_records_generation_failure_instead_of_raising():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis = (
                await _create_repo_issue_and_analysis(db)
            )

            fake_client = _FakeLLMClient(
                error=LLMGenerationError("model unavailable")
            )
            service = EngineeringPlanService(db, llm_client=fake_client)

            plan = await service.generate_plan(repository, issue, analysis)

            assert plan.status == EngineeringPlanStatus.FAILED.value
            assert plan.error_message == "model unavailable"

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_generate_plan_records_validation_failure_instead_of_raising():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis = (
                await _create_repo_issue_and_analysis(db)
            )

            bad_payload = {
                **_VALID_PLAN_PAYLOAD,
                "tasks": [
                    {**_VALID_PLAN_PAYLOAD["tasks"][0], "id": "T1", "dependencies": ["T2"]},
                    {**_VALID_PLAN_PAYLOAD["tasks"][0], "id": "T2", "dependencies": ["T1"]},
                ],
            }

            fake_client = _FakeLLMClient(result=bad_payload)
            service = EngineeringPlanService(db, llm_client=fake_client)

            plan = await service.generate_plan(repository, issue, analysis)

            assert plan.status == EngineeringPlanStatus.FAILED.value
            assert "Circular" in plan.error_message

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_generate_plan_works_with_default_mock_client():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis = (
                await _create_repo_issue_and_analysis(db)
            )

            service = EngineeringPlanService(db)

            plan = await service.generate_plan(repository, issue, analysis)

            assert plan.status == EngineeringPlanStatus.COMPLETED.value
            assert plan.model_used == "mock"

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_generate_plan_is_append_only():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis = (
                await _create_repo_issue_and_analysis(db)
            )

            service = EngineeringPlanService(db)

            first = await service.generate_plan(repository, issue, analysis)
            second = await service.generate_plan(repository, issue, analysis, regenerate=True)

            assert first.id != second.id

            history = await service.list_plans(issue.id)
            assert len(history) == 2

            latest = await service.get_latest_plan(issue.id)
            assert latest.id == second.id

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_generation_is_idempotent_for_an_analysis_unless_explicitly_regenerated():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis = await _create_repo_issue_and_analysis(db)
            client = _FakeLLMClient(result=_VALID_PLAN_PAYLOAD)
            service = EngineeringPlanService(db, llm_client=client)

            first = await service.generate_plan(repository, issue, analysis)
            reopened = await service.generate_plan(repository, issue, analysis)

            assert reopened.id == first.id
            assert client.calls == 1
            assert len(await service.list_plans(issue.id)) == 1

            regenerated = await service.generate_plan(
                repository, issue, analysis, regenerate=True
            )
            assert regenerated.id != first.id
            assert client.calls == 2
            assert len(await service.list_plans(issue.id)) == 2
            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_read_only_paths_never_construct_an_llm_client():
    async with AsyncSessionLocal() as db:
        try:
            _, issue, _ = await _create_repo_issue_and_analysis(db)

            with patch(
                "app.services.engineering_plan_service.get_llm_client"
            ) as mock_get_llm_client:
                service = EngineeringPlanService(db)

                await service.get_latest_plan(issue.id)
                await service.list_plans(issue.id)

                mock_get_llm_client.assert_not_called()

            await db.rollback()
        except Exception:
            await db.rollback()
            raise

@pytest.mark.asyncio
async def test_approve_plan_marks_it_approved():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis = (
                await _create_repo_issue_and_analysis(db)
            )
            service = EngineeringPlanService(db)

            plan = await service.generate_plan(repository, issue, analysis)
            approved = await service.approve_plan(plan)

            assert approved.approval_status == PlanApprovalStatus.APPROVED.value
            decision = await db.scalar(
                select(EngineeringPlanDecision).where(EngineeringPlanDecision.plan_id == plan.id)
            )
            assert decision is not None
            assert decision.decision == "approved"
            assert decision.plan_digest == service.decision_digest(plan)
            assert decision.actor_user_id is not None

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_plan_decision_rejects_foreign_actor_and_changed_plan_evidence():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis = await _create_repo_issue_and_analysis(db)
            service = EngineeringPlanService(db)
            plan = await service.generate_plan(repository, issue, analysis)
            await service.approve_plan(plan)
            decision = await db.scalar(
                select(EngineeringPlanDecision).where(EngineeringPlanDecision.plan_id == plan.id)
            )
            assert decision is not None

            with pytest.raises(EngineeringPlanApprovalError, match="another account"):
                await service.require_decision_binding(plan, actor_user_id=uuid4())

            plan.summary = f"{plan.summary} changed"
            await db.flush()
            with pytest.raises(EngineeringPlanApprovalError, match="changed after"):
                await service.require_decision_binding(
                    plan, actor_user_id=decision.actor_user_id
                )
            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_reject_plan_marks_it_rejected_without_touching_content():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis = (
                await _create_repo_issue_and_analysis(db)
            )
            service = EngineeringPlanService(db)

            plan = await service.generate_plan(repository, issue, analysis)
            original_summary = plan.summary

            rejected = await service.reject_plan(plan)

            assert rejected.approval_status == PlanApprovalStatus.REJECTED.value
            # Rejection must never touch the plan's actual content.
            assert rejected.summary == original_summary
            assert rejected.status == EngineeringPlanStatus.COMPLETED.value

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_cannot_approve_a_plan_that_failed_to_generate():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis = (
                await _create_repo_issue_and_analysis(db)
            )

            fake_client = _FakeLLMClient(error=LLMGenerationError("down"))
            service = EngineeringPlanService(db, llm_client=fake_client)

            plan = await service.generate_plan(repository, issue, analysis)
            assert plan.status == EngineeringPlanStatus.FAILED.value

            with pytest.raises(EngineeringPlanApprovalError, match="completed"):
                await service.approve_plan(plan)

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_cannot_decide_a_plan_twice():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue, analysis = (
                await _create_repo_issue_and_analysis(db)
            )
            service = EngineeringPlanService(db)

            plan = await service.generate_plan(repository, issue, analysis)
            await service.approve_plan(plan)

            with pytest.raises(EngineeringPlanApprovalError, match="already"):
                await service.reject_plan(plan)

            await db.rollback()
        except Exception:
            await db.rollback()
            raise
