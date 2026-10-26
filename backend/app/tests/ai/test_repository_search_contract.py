from types import SimpleNamespace
from uuid import uuid4

from sqlalchemy.dialects import postgresql

from app.repositories.repository_repository import RepositoryRepository


def run_immediate(coroutine):
    """Drive repository logic against deterministic awaitable fakes."""

    try:
        coroutine.send(None)
    except StopIteration as completed:
        return completed.value
    raise AssertionError("The unit unexpectedly attempted external async I/O")


class ScalarRows:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class QueryResult:
    def __init__(self, *, count=None, rows=None):
        self.count = count
        self.rows = rows or []

    def scalar_one(self):
        return self.count

    def scalars(self):
        return ScalarRows(self.rows)


class RecordingDatabase:
    def __init__(self, rows=None):
        self.statements = []
        self.results = [QueryResult(count=len(rows or [])), QueryResult(rows=rows)]

    async def execute(self, statement):
        self.statements.append(statement)
        return self.results.pop(0)


def compile_query(statement):
    compiled = statement.compile(dialect=postgresql.dialect())
    return str(compiled), compiled.params


def test_search_matches_name_owner_and_full_identity_with_literal_wildcards():
    account_id = uuid4()
    database = RecordingDatabase([SimpleNamespace(name="mobile")])
    repository = RepositoryRepository(database)

    rows, total = run_immediate(repository.list_by_github_account(
        account_id,
        search=r"Acme%_mobile",
        page=2,
        per_page=10,
    ))

    assert total == 1
    assert rows[0].name == "mobile"
    assert len(database.statements) == 2
    sql, params = compile_query(database.statements[1])
    assert "repositories.github_account_id" in sql
    assert "repositories.name ILIKE" in sql
    assert "repositories.full_name ILIKE" in sql
    assert "repositories.owner ILIKE" in sql
    assert sql.count("ESCAPE") == 3
    assert any(value == account_id for value in params.values())
    assert any(value == r"%Acme\%\_mobile%" for value in params.values())
    assert any(value == 10 for value in params.values())
    assert "lower(repositories.name)" in sql
    assert "repositories.id" in sql


def test_empty_search_result_preserves_account_scope_and_pagination():
    account_id = uuid4()
    database = RecordingDatabase([])

    rows, total = run_immediate(RepositoryRepository(database).list_by_github_account(
        account_id, search="missing", page=1, per_page=25,
    ))

    assert rows == []
    assert total == 0
    for statement in database.statements:
        sql, params = compile_query(statement)
        assert "repositories.github_account_id" in sql
        assert any(value == account_id for value in params.values())
