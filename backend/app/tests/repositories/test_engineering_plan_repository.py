import pytest
from uuid import uuid4

from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.issue_analysis import AnalysisStatus, IssueAnalysis
from app.models.repository import Repository
from app.models.user import User
from app.models.engineering_plan import EngineeringPlanStatus, PlanApprovalStatus
from app.repositories.engineering_plan_repository import (
    EngineeringPlanRepository,
)


async def _create_test_issue_and_analysis(db):
    user = User(
        email=f"plan-repo-test-{uuid4()}@example.com",
        username=f"plan_repo_test_{uuid4().hex[:8]}",
    )
    db.add(user)
    await db.flush()

    github_account = GitHubAccount(
        user_id=user.id,
        github_id=uuid4().int % 2_000_000_000,
        github_username=f"github_plan_repo_{uuid4().hex[:8]}",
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
    )
    db.add(repository)
    await db.flush()

    issue = Issue(
        repository_id=repository.id,
        github_id=uuid4().int % 2_000_000_000,
        number=1,
        title="Test issue",
        state="open",
        html_url="https://github.com/test-user/test-repo/issues/1",
        labels=[],
    )
    db.add(issue)
    await db.flush()

    analysis = IssueAnalysis(
        issue_id=issue.id,
        status=AnalysisStatus.COMPLETED.value,
        model_used="mock",
        problem_summary="Summary",
        possible_cause="Cause",
        severity="medium",
        affected_areas=[],
        recommendations=[],
    )
    db.add(analysis)
    await db.flush()

    return issue, analysis


@pytest.mark.asyncio
async def test_create_starts_with_empty_result_fields():
    async with AsyncSessionLocal() as db:
        try:
            issue, analysis = await _create_test_issue_and_analysis(db)
            repo = EngineeringPlanRepository(db)

            plan = await repo.create(
                issue_id=issue.id,
                analysis_id=analysis.id,
                status=EngineeringPlanStatus.IN_PROGRESS,
                model_used="mock",
            )

            assert plan.id is not None
            assert plan.issue_id == issue.id
            assert plan.analysis_id == analysis.id
            assert plan.status == EngineeringPlanStatus.IN_PROGRESS.value
            assert plan.tasks == []
            assert plan.testing_strategy == []
            assert plan.summary is None

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_mark_completed_fills_in_result_fields():
    async with AsyncSessionLocal() as db:
        try:
            issue, analysis = await _create_test_issue_and_analysis(db)
            repo = EngineeringPlanRepository(db)

            plan = await repo.create(
                issue_id=issue.id,
                analysis_id=analysis.id,
                status=EngineeringPlanStatus.IN_PROGRESS,
                model_used="mock",
            )

            tasks = [
                {
                    "id": "T1",
                    "title": "Do the thing",
                    "description": "Details",
                    "type": "backend",
                    "priority": "high",
                    "dependencies": [],
                    "estimated_complexity": "medium",
                }
            ]

            completed = await repo.mark_completed(
                plan,
                summary="Summary",
                approach="Approach",
                tasks=tasks,
                testing_strategy=["Test it."],
            )

            assert completed.id == plan.id
            assert completed.status == EngineeringPlanStatus.COMPLETED.value
            assert completed.summary == "Summary"
            assert completed.tasks == tasks
            assert completed.testing_strategy == ["Test it."]

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_mark_failed_records_error_message():
    async with AsyncSessionLocal() as db:
        try:
            issue, analysis = await _create_test_issue_and_analysis(db)
            repo = EngineeringPlanRepository(db)

            plan = await repo.create(
                issue_id=issue.id,
                analysis_id=analysis.id,
                status=EngineeringPlanStatus.IN_PROGRESS,
                model_used="mock",
            )

            failed = await repo.mark_failed(
                plan,
                error_message="Circular dependency detected.",
            )

            assert failed.status == EngineeringPlanStatus.FAILED.value
            assert failed.error_message == "Circular dependency detected."
            assert failed.summary is None

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_get_latest_and_list_return_most_recent_first():
    async with AsyncSessionLocal() as db:
        try:
            issue, analysis = await _create_test_issue_and_analysis(db)
            repo = EngineeringPlanRepository(db)

            first = await repo.create(
                issue_id=issue.id,
                analysis_id=analysis.id,
                status=EngineeringPlanStatus.COMPLETED,
                model_used="mock",
            )
            second = await repo.create(
                issue_id=issue.id,
                analysis_id=analysis.id,
                status=EngineeringPlanStatus.COMPLETED,
                model_used="mock",
            )

            latest = await repo.get_latest_by_issue_id(issue.id)
            assert latest.id == second.id

            plans = await repo.list_by_issue_id(issue.id)
            assert len(plans) == 2
            assert plans[0].id == second.id
            assert plans[1].id == first.id

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_get_latest_returns_none_when_no_plans_exist():
    async with AsyncSessionLocal() as db:
        try:
            issue, _ = await _create_test_issue_and_analysis(db)
            repo = EngineeringPlanRepository(db)

            assert await repo.get_latest_by_issue_id(issue.id) is None

            await db.rollback()
        except Exception:
            await db.rollback()
            raise

@pytest.mark.asyncio
async def test_new_plan_starts_awaiting_approval():
    async with AsyncSessionLocal() as db:
        try:
            issue, analysis = await _create_test_issue_and_analysis(db)
            repo = EngineeringPlanRepository(db)

            plan = await repo.create(
                issue_id=issue.id,
                analysis_id=analysis.id,
                status=EngineeringPlanStatus.IN_PROGRESS,
                model_used="mock",
            )

            assert plan.approval_status == PlanApprovalStatus.AWAITING_APPROVAL.value

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_update_approval_status_to_approved():
    async with AsyncSessionLocal() as db:
        try:
            issue, analysis = await _create_test_issue_and_analysis(db)
            repo = EngineeringPlanRepository(db)

            plan = await repo.create(
                issue_id=issue.id,
                analysis_id=analysis.id,
                status=EngineeringPlanStatus.COMPLETED,
                model_used="mock",
            )

            updated = await repo.update_approval_status(
                plan, PlanApprovalStatus.APPROVED
            )

            assert updated.id == plan.id
            assert updated.approval_status == PlanApprovalStatus.APPROVED.value

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_update_approval_status_to_rejected():
    async with AsyncSessionLocal() as db:
        try:
            issue, analysis = await _create_test_issue_and_analysis(db)
            repo = EngineeringPlanRepository(db)

            plan = await repo.create(
                issue_id=issue.id,
                analysis_id=analysis.id,
                status=EngineeringPlanStatus.COMPLETED,
                model_used="mock",
            )

            updated = await repo.update_approval_status(
                plan, PlanApprovalStatus.REJECTED
            )

            assert updated.approval_status == PlanApprovalStatus.REJECTED.value

            await db.rollback()
        except Exception:
            await db.rollback()
            raise
