import pytest
from uuid import uuid4

from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.models.repository import Repository
from app.models.user import User
from app.repositories.repository_repository import RepositoryRepository


async def _create_github_account(db) -> GitHubAccount:
    user = User(
        email=f"repo-repo-test-{uuid4()}@example.com",
        username=f"repo_repo_test_{uuid4().hex[:8]}",
    )
    db.add(user)
    await db.flush()

    github_account = GitHubAccount(
        user_id=user.id,
        github_id=uuid4().int % 2_000_000_000,
        github_username=f"github_repo_repo_{uuid4().hex[:8]}",
        access_token=f"test-token-{uuid4()}",
        avatar_url="https://github.com/test.png",
    )
    db.add(github_account)
    await db.flush()

    return github_account


@pytest.mark.asyncio
async def test_list_by_github_account_returns_total_count():
    async with AsyncSessionLocal() as db:
        try:
            github_account = await _create_github_account(db)

            repository_repository = RepositoryRepository(db)

            for name in ["alpha", "beta", "gamma"]:
                await repository_repository.create(
                    github_account_id=github_account.id,
                    github_id=uuid4().int % 2_000_000_000,
                    name=name,
                    full_name=f"test-user/{name}",
                    owner="test-user",
                    visibility="private",
                    default_branch="main",
                    html_url=f"https://github.com/test-user/{name}",
                )

            repositories, total_count = (
                await repository_repository.list_by_github_account(
                    github_account.id,
                )
            )

            assert total_count == 3
            assert len(repositories) == 3
            # Ordered by name.
            assert [r.name for r in repositories] == [
                "alpha",
                "beta",
                "gamma",
            ]

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_list_by_github_account_filters_by_search():
    async with AsyncSessionLocal() as db:
        try:
            github_account = await _create_github_account(db)

            repository_repository = RepositoryRepository(db)

            for name in ["devpilot-frontend", "devpilot-backend", "docs"]:
                await repository_repository.create(
                    github_account_id=github_account.id,
                    github_id=uuid4().int % 2_000_000_000,
                    name=name,
                    full_name=f"test-user/{name}",
                    owner="test-user",
                    visibility="private",
                    default_branch="main",
                    html_url=f"https://github.com/test-user/{name}",
                )

            repositories, total_count = (
                await repository_repository.list_by_github_account(
                    github_account.id,
                    search="devpilot",
                )
            )

            assert total_count == 2
            assert {r.name for r in repositories} == {
                "devpilot-frontend",
                "devpilot-backend",
            }

            owner_matches, owner_total = (
                await repository_repository.list_by_github_account(
                    github_account.id,
                    search="TEST-USER",
                )
            )
            assert owner_total == 3
            assert len(owner_matches) == 3

            full_name_matches, full_name_total = (
                await repository_repository.list_by_github_account(
                    github_account.id,
                    search="test-user/DEVpilot-front",
                )
            )
            assert full_name_total == 1
            assert full_name_matches[0].name == "devpilot-frontend"

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_list_by_github_account_treats_search_wildcards_as_literal_text():
    async with AsyncSessionLocal() as db:
        try:
            github_account = await _create_github_account(db)
            repository_repository = RepositoryRepository(db)

            for name in ["percent%repo", "percentXrepo", "under_repo", "underXrepo"]:
                await repository_repository.create(
                    github_account_id=github_account.id,
                    github_id=uuid4().int % 2_000_000_000,
                    name=name,
                    full_name=f"literal-owner/{name}",
                    owner="literal-owner",
                    visibility="private",
                    default_branch="main",
                    html_url=f"https://github.com/literal-owner/{name}",
                )

            percent, percent_total = await repository_repository.list_by_github_account(
                github_account.id, search="%",
            )
            underscore, underscore_total = await repository_repository.list_by_github_account(
                github_account.id, search="_",
            )

            assert percent_total == 1
            assert [item.name for item in percent] == ["percent%repo"]
            assert underscore_total == 1
            assert [item.name for item in underscore] == ["under_repo"]
            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_list_by_github_account_filters_visibility_and_language():
    async with AsyncSessionLocal() as db:
        try:
            github_account = await _create_github_account(db)
            repository_repository = RepositoryRepository(db)

            for name, visibility, language in [
                ("public-python", "public", "Python"),
                ("private-python", "private", "Python"),
                ("public-typescript", "public", "TypeScript"),
            ]:
                repository = await repository_repository.create(
                    github_account_id=github_account.id,
                    github_id=uuid4().int % 2_000_000_000,
                    name=name,
                    full_name=f"test-user/{name}",
                    owner="test-user",
                    visibility=visibility,
                    default_branch="main",
                    html_url=f"https://github.com/test-user/{name}",
                )
                repository.language = language
            await db.flush()

            repositories, total_count = (
                await repository_repository.list_by_github_account(
                    github_account.id,
                    visibility="public",
                    language="python",
                )
            )

            assert total_count == 1
            assert repositories[0].name == "public-python"
            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_list_by_github_account_paginates():
    async with AsyncSessionLocal() as db:
        try:
            github_account = await _create_github_account(db)

            repository_repository = RepositoryRepository(db)

            for i in range(5):
                await repository_repository.create(
                    github_account_id=github_account.id,
                    github_id=uuid4().int % 2_000_000_000,
                    name=f"repo-{i}",
                    full_name=f"test-user/repo-{i}",
                    owner="test-user",
                    visibility="private",
                    default_branch="main",
                    html_url=f"https://github.com/test-user/repo-{i}",
                )

            page_one, total = (
                await repository_repository.list_by_github_account(
                    github_account.id,
                    page=1,
                    per_page=2,
                )
            )
            assert total == 5
            assert len(page_one) == 2

            page_two, total = (
                await repository_repository.list_by_github_account(
                    github_account.id,
                    page=2,
                    per_page=2,
                )
            )
            assert total == 5
            assert len(page_two) == 2

            page_one_names = {r.name for r in page_one}
            page_two_names = {r.name for r in page_two}
            assert page_one_names.isdisjoint(page_two_names)

            await db.rollback()
        except Exception:
            await db.rollback()
            raise


@pytest.mark.asyncio
async def test_list_by_github_account_scoped_to_account():
    async with AsyncSessionLocal() as db:
        try:
            account_one = await _create_github_account(db)
            account_two = await _create_github_account(db)

            repository_repository = RepositoryRepository(db)

            await repository_repository.create(
                github_account_id=account_one.id,
                github_id=uuid4().int % 2_000_000_000,
                name="shared-repo",
                full_name="account-one/shared-repo",
                owner="account-one",
                visibility="private",
                default_branch="main",
                html_url="https://github.com/account-one/shared-repo",
            )

            await repository_repository.create(
                github_account_id=account_two.id,
                github_id=uuid4().int % 2_000_000_000,
                name="shared-repo",
                full_name="account-two/shared-repo",
                owner="account-two",
                visibility="private",
                default_branch="main",
                html_url="https://github.com/account-two/shared-repo",
            )

            repositories, total_count = (
                await repository_repository.list_by_github_account(
                    account_one.id,
                    search="shared",
                )
            )

            assert total_count == 1
            assert repositories[0].full_name == "account-one/shared-repo"

            await db.rollback()
        except Exception:
            await db.rollback()
            raise
