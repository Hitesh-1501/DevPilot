import pytest
from uuid import uuid4

from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.repository import Repository
from app.models.user import User
from app.services.issue_sync_service import IssueSyncService


async def _create_test_repository(db) -> Repository:
    user = User(
        email=f"issue-sync-test-{uuid4()}@example.com",
        username=f"issue_sync_test_{uuid4().hex[:8]}",
    )

    db.add(user)
    await db.flush()

    github_account = GitHubAccount(
        user_id=user.id,
        github_id=uuid4().int % 2_000_000_000,
        github_username=f"github_issue_sync_{uuid4().hex[:8]}",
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
async def test_sync_issue_creates_new_issue():
    async with AsyncSessionLocal() as db:
        try:
            repository = await _create_test_repository(db)

            github_issue = {
                "id": 700000001,
                "number": 42,
                "title": "Bug: crash on save",
                "body": "Steps to reproduce...",
                "state": "open",
                "html_url": (
                    "https://github.com/test-user/test-repo/issues/42"
                ),
                "comments": 3,
                "user": {"login": "octocat"},
                "assignee": {"login": "hubot"},
                "labels": [
                    {"name": "bug", "color": "d73a4a"},
                    {"name": "priority:high", "color": "eeeeee"},
                ],
                "created_at": "2024-01-01T10:00:00Z",
                "updated_at": "2024-01-02T10:00:00Z",
                "closed_at": None,
            }

            service = IssueSyncService(db)

            issue = await service.sync_issue(
                repository.id,
                github_issue,
            )

            assert issue.id is not None
            assert issue.repository_id == repository.id
            assert issue.github_id == 700000001
            assert issue.number == 42
            assert issue.title == "Bug: crash on save"
            assert issue.state == "open"
            assert issue.labels == ["bug", "priority:high"]
            assert issue.author_login == "octocat"
            assert issue.assignee_login == "hubot"
            assert issue.comments_count == 3
            assert issue.github_created_at is not None
            assert issue.github_updated_at is not None
            assert issue.closed_at is None

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_sync_issue_updates_existing_issue():
    async with AsyncSessionLocal() as db:
        try:
            repository = await _create_test_repository(db)

            github_issue = {
                "id": 700000002,
                "number": 8,
                "title": "Initial title",
                "body": "Initial body",
                "state": "open",
                "html_url": (
                    "https://github.com/test-user/test-repo/issues/8"
                ),
                "comments": 0,
                "user": {"login": "octocat"},
                "assignee": None,
                "labels": [],
                "created_at": "2024-01-01T10:00:00Z",
                "updated_at": "2024-01-01T10:00:00Z",
                "closed_at": None,
            }

            service = IssueSyncService(db)

            first_sync = await service.sync_issue(
                repository.id,
                github_issue,
            )

            original_id = first_sync.id

            assert first_sync.state == "open"
            assert first_sync.assignee_login is None

            updated_github_issue = {
                **github_issue,
                "title": "Updated title",
                "state": "closed",
                "assignee": {"login": "hubot"},
                "labels": [{"name": "wontfix", "color": "ffffff"}],
                "comments": 4,
                "updated_at": "2024-01-05T10:00:00Z",
                "closed_at": "2024-01-05T10:00:00Z",
            }

            second_sync = await service.sync_issue(
                repository.id,
                updated_github_issue,
            )

            # Same local row, same GitHub identity.
            assert second_sync.id == original_id
            assert second_sync.github_id == 700000002
            assert second_sync.number == 8

            # Fields reflect the latest GitHub state.
            assert second_sync.title == "Updated title"
            assert second_sync.state == "closed"
            assert second_sync.assignee_login == "hubot"
            assert second_sync.labels == ["wontfix"]
            assert second_sync.comments_count == 4
            assert second_sync.closed_at is not None

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_sync_issue_reopen_clears_closed_at():
    async with AsyncSessionLocal() as db:
        try:
            repository = await _create_test_repository(db)

            closed_issue = {
                "id": 700000003,
                "number": 9,
                "title": "Flaky test",
                "state": "closed",
                "html_url": (
                    "https://github.com/test-user/test-repo/issues/9"
                ),
                "comments": 0,
                "user": {"login": "octocat"},
                "labels": [],
                "created_at": "2024-01-01T10:00:00Z",
                "updated_at": "2024-01-02T10:00:00Z",
                "closed_at": "2024-01-02T10:00:00Z",
            }

            service = IssueSyncService(db)

            first_sync = await service.sync_issue(
                repository.id,
                closed_issue,
            )

            assert first_sync.closed_at is not None

            reopened_issue = {
                **closed_issue,
                "state": "open",
                "closed_at": None,
                "updated_at": "2024-01-03T10:00:00Z",
            }

            second_sync = await service.sync_issue(
                repository.id,
                reopened_issue,
            )

            assert second_sync.state == "open"
            assert second_sync.closed_at is None

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_sync_issues_syncs_a_batch_in_order():
    async with AsyncSessionLocal() as db:
        try:
            repository = await _create_test_repository(db)

            github_issues = [
                {
                    "id": 700000010 + i,
                    "number": i + 1,
                    "title": f"Issue {i + 1}",
                    "state": "open",
                    "html_url": (
                        f"https://github.com/test-user/test-repo/"
                        f"issues/{i + 1}"
                    ),
                    "comments": 0,
                    "user": {"login": "octocat"},
                    "labels": [],
                    "created_at": "2024-01-01T10:00:00Z",
                    "updated_at": "2024-01-01T10:00:00Z",
                    "closed_at": None,
                }
                for i in range(3)
            ]

            service = IssueSyncService(db)

            synced = await service.sync_issues(
                repository.id,
                github_issues,
            )

            assert len(synced) == 3
            assert [issue.number for issue in synced] == [1, 2, 3]
            assert all(
                issue.repository_id == repository.id
                for issue in synced
            )

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


def test_extract_labels_handles_dicts_and_strings():
    dict_labels = IssueSyncService._extract_labels(
        {"labels": [{"name": "bug"}, {"name": "urgent"}, {}]}
    )
    assert dict_labels == ["bug", "urgent"]

    string_labels = IssueSyncService._extract_labels(
        {"labels": ["bug", "urgent"]}
    )
    assert string_labels == ["bug", "urgent"]

    no_labels = IssueSyncService._extract_labels({})
    assert no_labels == []


def test_extract_assignee_login_prefers_assignee_then_assignees():
    assert (
        IssueSyncService._extract_assignee_login(
            {"assignee": {"login": "hubot"}}
        )
        == "hubot"
    )

    assert (
        IssueSyncService._extract_assignee_login(
            {"assignee": None, "assignees": [{"login": "octocat"}]}
        )
        == "octocat"
    )

    assert (
        IssueSyncService._extract_assignee_login(
            {"assignee": None, "assignees": []}
        )
        is None
    )
