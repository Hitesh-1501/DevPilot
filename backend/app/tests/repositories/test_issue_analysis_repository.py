import pytest
from uuid import uuid4

from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.repository import Repository
from app.models.user import User
from app.models.issue_analysis import AnalysisStatus
from app.repositories.issue_analysis_repository import IssueAnalysisRepository


async def _create_test_issue(db) -> Issue:
    user = User(
        email=f"analysis-repo-test-{uuid4()}@example.com",
        username=f"analysis_repo_test_{uuid4().hex[:8]}",
    )
    db.add(user)
    await db.flush()

    github_account = GitHubAccount(
        user_id=user.id,
        github_id=uuid4().int % 2_000_000_000,
        github_username=f"github_analysis_repo_{uuid4().hex[:8]}",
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

    return issue


@pytest.mark.asyncio
async def test_create_starts_in_requested_status():
    async with AsyncSessionLocal() as db:
        try:
            issue = await _create_test_issue(db)
            repo = IssueAnalysisRepository(db)

            analysis = await repo.create(
                issue_id=issue.id,
                status=AnalysisStatus.IN_PROGRESS,
                model_used="mock",
            )

            assert analysis.id is not None
            assert analysis.issue_id == issue.id
            assert analysis.status == AnalysisStatus.IN_PROGRESS.value
            assert analysis.model_used == "mock"
            assert analysis.affected_areas == []
            assert analysis.recommendations == []
            assert analysis.problem_summary is None

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_mark_completed_fills_in_result_fields():
    async with AsyncSessionLocal() as db:
        try:
            issue = await _create_test_issue(db)
            repo = IssueAnalysisRepository(db)

            analysis = await repo.create(
                issue_id=issue.id,
                status=AnalysisStatus.IN_PROGRESS,
                model_used="mock",
            )

            completed = await repo.mark_completed(
                analysis,
                problem_summary="Summary",
                possible_cause="Cause",
                severity="high",
                affected_areas=["auth"],
                recommendations=["Do X"],
                confidence=0.8,
            )

            assert completed.id == analysis.id
            assert completed.status == AnalysisStatus.COMPLETED.value
            assert completed.problem_summary == "Summary"
            assert completed.severity == "high"
            assert completed.affected_areas == ["auth"]
            assert completed.confidence == 0.8

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_mark_failed_records_error_message():
    async with AsyncSessionLocal() as db:
        try:
            issue = await _create_test_issue(db)
            repo = IssueAnalysisRepository(db)

            analysis = await repo.create(
                issue_id=issue.id,
                status=AnalysisStatus.IN_PROGRESS,
                model_used="mock",
            )

            failed = await repo.mark_failed(
                analysis,
                error_message="provider timed out",
            )

            assert failed.status == AnalysisStatus.FAILED.value
            assert failed.error_message == "provider timed out"
            # A failed run still has no result fields populated.
            assert failed.problem_summary is None

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_get_latest_by_issue_id_returns_most_recent():
    async with AsyncSessionLocal() as db:
        try:
            issue = await _create_test_issue(db)
            repo = IssueAnalysisRepository(db)

            first = await repo.create(
                issue_id=issue.id,
                status=AnalysisStatus.COMPLETED,
                model_used="mock",
            )
            second = await repo.create(
                issue_id=issue.id,
                status=AnalysisStatus.COMPLETED,
                model_used="mock",
            )

            latest = await repo.get_latest_by_issue_id(issue.id)

            assert latest is not None
            assert latest.id == second.id
            assert latest.id != first.id

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_list_by_issue_id_returns_all_most_recent_first():
    async with AsyncSessionLocal() as db:
        try:
            issue = await _create_test_issue(db)
            repo = IssueAnalysisRepository(db)

            first = await repo.create(
                issue_id=issue.id,
                status=AnalysisStatus.COMPLETED,
                model_used="mock",
            )
            second = await repo.create(
                issue_id=issue.id,
                status=AnalysisStatus.COMPLETED,
                model_used="mock",
            )

            analyses = await repo.list_by_issue_id(issue.id)

            assert len(analyses) == 2
            assert analyses[0].id == second.id
            assert analyses[1].id == first.id

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_get_latest_returns_none_when_no_analyses_exist():
    async with AsyncSessionLocal() as db:
        try:
            issue = await _create_test_issue(db)
            repo = IssueAnalysisRepository(db)

            latest = await repo.get_latest_by_issue_id(issue.id)

            assert latest is None

            await db.rollback()
        except Exception:
            await db.rollback()
            raise
