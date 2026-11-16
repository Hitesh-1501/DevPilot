import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.repository import Repository
from app.repositories.repository_repository import RepositoryRepository


@pytest.mark.asyncio
async def test_get_by_id():
    repository_id = uuid.uuid4()

    db = AsyncMock()
    result = MagicMock()
    repository = Repository(id=repository_id)

    result.scalar_one_or_none.return_value = repository
    db.execute.return_value = result

    repository_repository = RepositoryRepository(db)

    found = await repository_repository.get_by_id(repository_id)

    assert found is repository
    db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_by_github_id():
    github_account_id = uuid.uuid4()
    github_id = 123456789

    db = AsyncMock()
    result = MagicMock()
    repository = Repository(github_id=github_id)

    result.scalar_one_or_none.return_value = repository
    db.execute.return_value = result

    repository_repository = RepositoryRepository(db)

    found = await repository_repository.get_by_github_id(
        github_account_id,
        github_id,
    )

    assert found is repository
    db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_get_by_full_name():
    github_account_id = uuid.uuid4()
    full_name = "dwarkadhish/devpilot"

    db = AsyncMock()
    result = MagicMock()
    repository = Repository(full_name=full_name)

    result.scalar_one_or_none.return_value = repository
    db.execute.return_value = result

    repository_repository = RepositoryRepository(db)

    found = await repository_repository.get_by_full_name(
        github_account_id,
        full_name,
    )

    assert found is repository
    db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_list_by_github_account():
    github_account_id = uuid.uuid4()

    db = AsyncMock()
    count_result = MagicMock()
    list_result = MagicMock()

    repositories = [
        Repository(name="alpha"),
        Repository(name="beta"),
    ]

    count_result.scalar_one.return_value = 2
    list_result.scalars.return_value.all.return_value = repositories
    db.execute.side_effect = [count_result, list_result]

    repository_repository = RepositoryRepository(db)

    found, total_count = await repository_repository.list_by_github_account(
        github_account_id
    )

    assert found == repositories
    assert total_count == 2
    assert db.execute.await_count == 2


@pytest.mark.asyncio
async def test_create():
    github_account_id = uuid.uuid4()

    db = MagicMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()

    repository_repository = RepositoryRepository(db)

    repository = await repository_repository.create(
        github_account_id=github_account_id,
        github_id=123456789,
        name="devpilot",
        full_name="dwarkadhish/devpilot",
        owner="dwarkadhish",
        visibility="public",
        default_branch="main",
        html_url="https://github.com/dwarkadhish/devpilot",
        description="DevPilot project",
        language="Python",
    )

    assert repository.github_account_id == github_account_id
    assert repository.github_id == 123456789
    assert repository.name == "devpilot"
    assert repository.full_name == "dwarkadhish/devpilot"
    assert repository.owner == "dwarkadhish"
    assert repository.visibility == "public"
    assert repository.default_branch == "main"
    assert repository.language == "Python"

    db.add.assert_called_once_with(repository)
    db.flush.assert_awaited_once()
    db.refresh.assert_awaited_once_with(repository)


@pytest.mark.asyncio
async def test_update():
    repository = Repository(
        name="old-name",
        full_name="owner/old-name",
        owner="owner",
        visibility="public",
        default_branch="main",
        html_url="https://github.com/owner/old-name",
    )

    db = MagicMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    repository_repository = RepositoryRepository(db)

    updated = await repository_repository.update(
        repository,
        name="new-name",
        full_name="owner/new-name",
        description="Updated description",
        default_branch="develop",
        language="Python",
    )

    assert updated is repository
    assert repository.name == "new-name"
    assert repository.full_name == "owner/new-name"
    assert repository.description == "Updated description"
    assert repository.default_branch == "develop"
    assert repository.language == "Python"

    db.flush.assert_awaited_once()
    db.refresh.assert_awaited_once_with(repository)


@pytest.mark.asyncio
async def test_delete():
    repository = Repository(
        name="devpilot",
        full_name="owner/devpilot",
        owner="owner",
        visibility="public",
        default_branch="main",
        html_url="https://github.com/owner/devpilot",
    )

    db = MagicMock()
    db.delete = AsyncMock()
    db.flush = AsyncMock()
    repository_repository = RepositoryRepository(db)

    result = await repository_repository.delete(repository)

    assert result is None
    db.delete.assert_awaited_once_with(repository)
    db.flush.assert_awaited_once()
