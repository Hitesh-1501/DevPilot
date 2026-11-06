import pytest
from uuid import uuid4
from unittest.mock import patch

from ai.context.issue_context import IssueComment
from ai.llm.base import LLMClient, LLMGenerationError
from ai.llm.mock_client import MockLLMClient
from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.issue_analysis import AnalysisStatus
from app.models.repository import Repository
from app.models.user import User
from app.services.issue_analysis_service import IssueAnalysisService


class _FakeLLMClient(LLMClient):
    def __init__(self, result=None, error=None):
        self._result = result
        self._error = error

    @property
    def model_name(self) -> str:
        return "fake-model"

    async def generate_structured(self, *, system_prompt, user_prompt, response_model):
        if self._error is not None:
            raise self._error
        return response_model.model_validate(self._result)


async def _create_repo_and_issue(db):
    user = User(
        email=f"analysis-service-test-{uuid4()}@example.com",
        username=f"analysis_service_test_{uuid4().hex[:8]}",
    )
    db.add(user)
    await db.flush()

    github_account = GitHubAccount(
        user_id=user.id,
        github_id=uuid4().int % 2_000_000_000,
        github_username=f"github_analysis_service_{uuid4().hex[:8]}",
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
        body="It broke when I clicked the button.",
        state="open",
        html_url="https://github.com/test-user/test-repo/issues/5",
        labels=["bug"],
        author_login="octocat",
    )
    db.add(issue)
    await db.flush()

    return repository, issue


@pytest.mark.asyncio
async def test_analyze_issue_persists_a_completed_analysis():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue = await _create_repo_and_issue(db)

            fake_client = _FakeLLMClient(
                result={
                    "problem_summary": "The button handler throws.",
                    "possible_cause": "Null reference in the click handler.",
                    "severity": "high",
                    "affected_areas": ["ui"],
                    "recommendations": ["Add a null check."],
                    "confidence": 0.75,
                }
            )

            service = IssueAnalysisService(db, llm_client=fake_client)

            analysis = await service.analyze_issue(
                repository,
                issue,
                comments=[
                    IssueComment(author_login="hubot", body="Can repro."),
                ],
                reusable_knowledge=[{
                    "knowledge_id": str(uuid4()),
                    "evidence_digest": "a" * 64,
                    "issue": {"title": "Prior reviewed issue"},
                    "solution_summary": "Validate current input before processing.",
                    "lessons": [{"kind": "review", "text": "Recheck current evidence."}],
                    "source_alignment": "different_source",
                    "trust_label": "untrusted_supplemental",
                }],
            )

            assert analysis.issue_id == issue.id
            assert analysis.status == AnalysisStatus.COMPLETED.value
            assert analysis.model_used == "fake-model"
            assert analysis.problem_summary == "The button handler throws."
            assert analysis.severity == "high"
            assert analysis.affected_areas == ["ui"]
            assert analysis.confidence == 0.75
            assert len(analysis.reusable_knowledge) == 1
            assert analysis.reusable_knowledge[0]["trust_label"] == "untrusted_supplemental"

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_analyze_issue_records_failure_instead_of_raising():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue = await _create_repo_and_issue(db)

            fake_client = _FakeLLMClient(
                error=LLMGenerationError("model provider unavailable")
            )

            service = IssueAnalysisService(db, llm_client=fake_client)

            # Should not raise — a failed run is a normal, recorded
            # outcome, not an exception for the caller to handle.
            analysis = await service.analyze_issue(repository, issue)

            assert analysis.status == AnalysisStatus.FAILED.value
            assert analysis.error_message == "model provider unavailable"
            assert analysis.problem_summary is None

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_analyze_issue_works_with_explicit_mock_client():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue = await _create_repo_and_issue(db)

            # Explicitly inject the mock so this test never calls Gemini,
            # even when GEMINI_API_KEY is present in the test environment.
            service = IssueAnalysisService(
                db,
                llm_client=MockLLMClient(),
            )

            analysis = await service.analyze_issue(repository, issue)

            assert analysis.status == AnalysisStatus.COMPLETED.value
            assert analysis.model_used == "mock"

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_analyze_issue_is_append_only():
    async with AsyncSessionLocal() as db:
        try:
            repository, issue = await _create_repo_and_issue(db)

            # Explicitly use the mock client so repeated analyses remain
            # deterministic and do not make real Gemini API calls.
            service = IssueAnalysisService(
                db,
                llm_client=MockLLMClient(),
            )

            first = await service.analyze_issue(repository, issue)
            second = await service.analyze_issue(repository, issue)

            assert first.id != second.id

            history = await service.list_analyses(issue.id)
            assert len(history) == 2

            latest = await service.get_latest_analysis(issue.id)
            assert latest.id == second.id

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_get_latest_analysis_returns_none_when_never_analyzed():
    async with AsyncSessionLocal() as db:
        try:
            _, issue = await _create_repo_and_issue(db)

            service = IssueAnalysisService(db)

            assert await service.get_latest_analysis(issue.id) is None
            assert await service.list_analyses(issue.id) == []

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_read_only_paths_never_construct_an_llm_client():
    """get_latest_analysis/list_analyses shouldn't need any LLM client
    at all — resolving one (which means constructing a real Gemini
    client when GEMINI_API_KEY is set) should only happen lazily,
    inside analyze_issue, when analysis is actually requested."""

    async with AsyncSessionLocal() as db:
        try:
            _, issue = await _create_repo_and_issue(db)

            with patch(
                "app.services.issue_analysis_service.get_llm_client"
            ) as mock_get_llm_client:
                service = IssueAnalysisService(db)

                await service.get_latest_analysis(issue.id)
                await service.list_analyses(issue.id)

                mock_get_llm_client.assert_not_called()

            await db.rollback()
        except Exception:
            await db.rollback()
            raise
