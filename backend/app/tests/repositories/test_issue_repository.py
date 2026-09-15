import pytest
from uuid import uuid4

from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.issue import Issue
from app.models.repository import Repository
from app.models.user import User
from app.repositories.issue_repository import IssueRepository


async def _create_test_repository(db) -> Repository:
    user = User(
        email=f"issue-repo-test-{uuid4()}@example.com",
        username=f"issue_repo_test_{uuid4().hex[:8]}",
    )

    db.add(user)
    await db.flush()

    github_account = GitHubAccount(
        user_id=user.id,
        github_id=uuid4().int % 2_000_000_000,
        github_username=f"github_issue_repo_{uuid4().hex[:8]}",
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

    return repository


@pytest.mark.asyncio
async def test_issue_repository_create_and_get():
    async with AsyncSessionLocal() as db:
        try:
            repository = await _create_test_repository(db)

            issue_repository = IssueRepository(db)

            github_id = uuid4().int % 2_000_000_000

            issue = await issue_repository.create(
                repository_id=repository.id,
                github_id=github_id,
                number=42,
                title="Bug: crash on save",
                state="open",
                html_url="https://github.com/test-user/test-repo/issues/42",
                body="Steps to reproduce...",
                labels=["bug", "priority:high"],
                author_login="octocat",
                assignee_login="hubot",
                comments_count=3,
            )

            assert issue.id is not None
            assert issue.repository_id == repository.id
            assert issue.github_id == github_id
            assert issue.number == 42
            assert issue.title == "Bug: crash on save"
            assert issue.labels == ["bug", "priority:high"]
            assert issue.author_login == "octocat"
            assert issue.assignee_login == "hubot"
            assert issue.comments_count == 3

            fetched_by_id = await issue_repository.get_by_id(issue.id)
            assert fetched_by_id is not None
            assert fetched_by_id.github_id == github_id

            fetched_by_github_id = (
                await issue_repository.get_by_github_id(github_id)
            )
            assert fetched_by_github_id is not None
            assert fetched_by_github_id.id == issue.id

            fetched_by_number = (
                await issue_repository.get_by_repository_and_number(
                    repository.id,
                    42,
                )
            )
            assert fetched_by_number is not None
            assert fetched_by_number.id == issue.id

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_issue_repository_update():
    async with AsyncSessionLocal() as db:
        try:
            repository = await _create_test_repository(db)

            issue_repository = IssueRepository(db)

            issue = await issue_repository.create(
                repository_id=repository.id,
                github_id=uuid4().int % 2_000_000_000,
                number=7,
                title="Original title",
                state="open",
                html_url="https://github.com/test-user/test-repo/issues/7",
                labels=["bug"],
                assignee_login="hubot",
                comments_count=1,
            )

            updated = await issue_repository.update(
                issue,
                title="Updated title",
                state="closed",
                labels=["bug", "wontfix"],
                assignee_login=None,
                comments_count=5,
                closed_at=None,
            )

            assert updated.id == issue.id
            assert updated.title == "Updated title"
            assert updated.state == "closed"
            assert updated.labels == ["bug", "wontfix"]
            assert updated.assignee_login is None
            assert updated.comments_count == 5

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_issue_repository_list_by_repository_filters_and_paginates():
    async with AsyncSessionLocal() as db:
        try:
            repository = await _create_test_repository(db)

            issue_repository = IssueRepository(db)

            for i in range(5):
                await issue_repository.create(
                    repository_id=repository.id,
                    github_id=(uuid4().int % 2_000_000_000) + i,
                    number=i + 1,
                    title=f"Open issue {i}",
                    state="open",
                    html_url=(
                        f"https://github.com/test-user/test-repo/"
                        f"issues/{i + 1}"
                    ),
                )

            await issue_repository.create(
                repository_id=repository.id,
                github_id=uuid4().int % 2_000_000_000,
                number=99,
                title="Closed issue: fixed the crash",
                state="closed",
                html_url=(
                    "https://github.com/test-user/test-repo/issues/99"
                ),
            )

            # state filter
            open_issues, open_count = (
                await issue_repository.list_by_repository(
                    repository.id,
                    state="open",
                    per_page=100,
                )
            )
            assert open_count == 5
            assert len(open_issues) == 5
            assert all(issue.state == "open" for issue in open_issues)

            all_issues, all_count = (
                await issue_repository.list_by_repository(
                    repository.id,
                    state="all",
                    per_page=100,
                )
            )
            assert all_count == 6
            assert len(all_issues) == 6

            # search filter
            search_issues, search_count = (
                await issue_repository.list_by_repository(
                    repository.id,
                    state="all",
                    search="crash",
                    per_page=100,
                )
            )
            assert search_count == 1
            assert search_issues[0].title == (
                "Closed issue: fixed the crash"
            )

            # pagination
            page_one, total = await issue_repository.list_by_repository(
                repository.id,
                state="open",
                page=1,
                per_page=2,
            )
            assert total == 5
            assert len(page_one) == 2

            page_two, total = await issue_repository.list_by_repository(
                repository.id,
                state="open",
                page=2,
                per_page=2,
            )
            assert total == 5
            assert len(page_two) == 2

            page_one_numbers = {issue.number for issue in page_one}
            page_two_numbers = {issue.number for issue in page_two}
            assert page_one_numbers.isdisjoint(page_two_numbers)

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_issue_repository_delete():
    async with AsyncSessionLocal() as db:
        try:
            repository = await _create_test_repository(db)

            issue_repository = IssueRepository(db)

            issue = await issue_repository.create(
                repository_id=repository.id,
                github_id=uuid4().int % 2_000_000_000,
                number=13,
                title="Temporary issue",
                state="open",
                html_url=(
                    "https://github.com/test-user/test-repo/issues/13"
                ),
            )

            issue_id = issue.id

            await issue_repository.delete(issue)

            fetched = await issue_repository.get_by_id(issue_id)
            assert fetched is None

            await db.rollback()
        except Exception:
            await db.rollback()
            raise
