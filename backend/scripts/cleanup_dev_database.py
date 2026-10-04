"""Remove leftover automated-test data from the DevPilot dev database.

Why this exists
---------------
Before the test-suite was isolated (see ``app/tests/conftest.py``) every
``pytest`` run wrote fake users, GitHub accounts, repositories, issues,
analyses and plans into the real dev database. This script removes that
data, keeps your real accounts, and prunes stale login sessions.

It is a DRY RUN by default - nothing is deleted until you pass --apply.

How rows are classified
-----------------------
A user is treated as *test data* if ANY of these is true:

* its GitHub access token starts with ``test-token`` or ``fake``
* its email ends with ``@example.com`` / ``@example.org`` / ``@test.com``

Everything else is treated as a real account and kept. If you'd rather
state exactly which accounts are real, use ``--only-keep``: every user
NOT listed is removed.

Deleting a user removes everything that belongs to them, because every
table is linked to ``users`` through ON DELETE CASCADE foreign keys:

    users -> github_accounts -> repositories -> project_configurations
                                             -> issues -> issue_analyses
                                                       -> engineering_plans
    users -> user_sessions

Usage (run from the ``backend/`` folder)
----------------------------------------
    python -m scripts.cleanup_dev_database                 # dry run
    python -m scripts.cleanup_dev_database --apply         # really delete
    python -m scripts.cleanup_dev_database --only-keep Hitesh-1501 --only-keep other-user --apply
    python -m scripts.cleanup_dev_database --summary       # per-user data counts only
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from dataclasses import dataclass
from pathlib import Path

# Make ``app`` importable when run as ``python -m scripts.cleanup_dev_database``
# or ``python scripts/cleanup_dev_database.py`` from backend/.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
PROJECT_ROOT = BACKEND_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402

from app.core.config import settings  # noqa: E402

if sys.platform == "win32":
    # psycopg3 needs the selector event loop on Windows.
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Real users may be signed in on several devices; keep this many of the
# newest sessions per user and drop the rest.
MAX_SESSIONS_PER_USER = 5

TEST_TOKEN_PREFIXES = ("test-token", "fake")
TEST_EMAIL_SUFFIXES = ("@example.com", "@example.org", "@test.com")

TABLES = (
    "users",
    "github_accounts",
    "user_sessions",
    "repositories",
    "project_configurations",
    "issues",
    "issue_analyses",
    "engineering_plans",
)

USER_REPORT_SQL = text(
    """
    SELECT
        u.id,
        u.username,
        u.email,
        ga.access_token,
        (SELECT count(*) FROM user_sessions s WHERE s.user_id = u.id)
            AS sessions,
        (SELECT count(*) FROM repositories r
            WHERE r.github_account_id = ga.id) AS repositories,
        (SELECT count(*) FROM project_configurations pc
            JOIN repositories r ON r.id = pc.repository_id
            WHERE r.github_account_id = ga.id) AS configurations,
        (SELECT count(*) FROM issues i
            JOIN repositories r ON r.id = i.repository_id
            WHERE r.github_account_id = ga.id) AS issues,
        (SELECT count(*) FROM issue_analyses a
            JOIN issues i ON i.id = a.issue_id
            JOIN repositories r ON r.id = i.repository_id
            WHERE r.github_account_id = ga.id) AS analyses,
        (SELECT count(*) FROM engineering_plans p
            JOIN issues i ON i.id = p.issue_id
            JOIN repositories r ON r.id = i.repository_id
            WHERE r.github_account_id = ga.id) AS plans
    FROM users u
    LEFT JOIN github_accounts ga ON ga.user_id = u.id
    ORDER BY u.created_at
    """
)


@dataclass
class UserRow:
    id: object
    username: str
    email: str
    access_token: str | None
    sessions: int
    repositories: int
    configurations: int
    issues: int
    analyses: int
    plans: int
    keep: bool = True
    reason: str = ""


def classify(row: UserRow, only_keep: set[str]) -> None:
    if only_keep:
        row.keep = row.username.lower() in only_keep
        row.reason = "listed in --only-keep" if row.keep else "not in --only-keep"
        return

    token = row.access_token or ""
    email = row.email.lower()

    if token.startswith(TEST_TOKEN_PREFIXES):
        row.keep, row.reason = False, "test access token"
    elif email.endswith(TEST_EMAIL_SUFFIXES):
        row.keep, row.reason = False, "test e-mail address"
    else:
        row.keep, row.reason = True, "real account"


async def load_users(connection) -> list[UserRow]:
    result = await connection.execute(USER_REPORT_SQL)
    return [UserRow(**dict(row._mapping)) for row in result]


async def table_counts(connection) -> dict[str, int]:
    counts: dict[str, int] = {}
    for table in TABLES:
        counts[table] = (
            await connection.execute(text(f"SELECT count(*) FROM {table}"))
        ).scalar_one()
    return counts


def print_users(users: list[UserRow], *, with_decision: bool) -> None:
    header = (
        f"{'username':<26}{'email':<34}{'sess':>5}{'repo':>6}{'cfg':>5}"
        f"{'issue':>7}{'anal':>6}{'plan':>6}"
    )
    if with_decision:
        header += "  decision"
    print(header)
    print("-" * len(header))

    for user in users:
        line = (
            f"{user.username[:25]:<26}{user.email[:33]:<34}"
            f"{user.sessions:>5}{user.repositories:>6}{user.configurations:>5}"
            f"{user.issues:>7}{user.analyses:>6}{user.plans:>6}"
        )
        if with_decision:
            line += f"  {'KEEP  ' if user.keep else 'DELETE'} ({user.reason})"
        print(line)


def print_counts(title: str, counts: dict[str, int]) -> None:
    print(f"\n{title}")
    for table in TABLES:
        print(f"  {table:<24}{counts[table]:>7}")


async def run(args: argparse.Namespace) -> int:
    database = make_url(settings.DATABASE_URL).database or ""

    if database.endswith("_test"):
        print(
            f"Refusing to run: '{database}' is the test database "
            "(it is wiped automatically). Point DATABASE_URL at your dev DB."
        )
        return 2

    engine = create_async_engine(settings.DATABASE_URL)
    only_keep = {name.lower() for name in args.only_keep}

    try:
        async with engine.begin() as connection:
            users = await load_users(connection)

            if args.summary:
                print(f"Database: {database}\n")
                print_users(users, with_decision=False)
                print_counts("Total rows", await table_counts(connection))
                return 0

            for user in users:
                classify(user, only_keep)

            to_delete = [user for user in users if not user.keep]
            to_keep = [user for user in users if user.keep]

            print(f"Database: {database}\n")
            print_users(users, with_decision=True)

            before = await table_counts(connection)
            print_counts("Rows before", before)
            print(
                f"\n{len(to_keep)} user(s) kept, {len(to_delete)} user(s) "
                "(and all of their data) to delete."
            )

            if only_keep:
                missing = only_keep - {user.username.lower() for user in users}
                if missing:
                    print(
                        "Warning: --only-keep names not found in the database: "
                        + ", ".join(sorted(missing))
                    )

            if not to_keep and not args.allow_empty:
                print(
                    "\nAborting: this would delete EVERY user. Check the "
                    "list above, use --only-keep, or pass --allow-empty."
                )
                return 1

            if not args.apply:
                print("\nDry run - nothing was changed. Re-run with --apply.")
                return 0

            if not args.yes:
                answer = input(
                    f"\nType DELETE to remove {len(to_delete)} user(s) from "
                    f"'{database}': "
                )
                if answer.strip() != "DELETE":
                    print("Cancelled - nothing was changed.")
                    return 1

            if to_delete:
                await connection.execute(
                    text("DELETE FROM users WHERE id = ANY(:ids)"),
                    {"ids": [user.id for user in to_delete]},
                )

            # Session hygiene for the accounts we kept.
            await connection.execute(
                text("DELETE FROM user_sessions WHERE expires_at <= now()")
            )
            await connection.execute(
                text(
                    """
                    DELETE FROM user_sessions
                    WHERE id IN (
                        SELECT id FROM (
                            SELECT id,
                                   row_number() OVER (
                                       PARTITION BY user_id
                                       ORDER BY created_at DESC
                                   ) AS position
                            FROM user_sessions
                        ) ranked
                        WHERE ranked.position > :keep
                    )
                    """
                ),
                {"keep": MAX_SESSIONS_PER_USER},
            )

            after = await table_counts(connection)
            print_counts("Rows after", after)
            print("\nDone. Changes committed.")
            return 0
    finally:
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Remove leftover test data from the DevPilot dev database."
    )
    parser.add_argument("--apply", action="store_true", help="Actually delete (default is a dry run).")
    parser.add_argument("--yes", action="store_true", help="Skip the typed confirmation.")
    parser.add_argument(
        "--only-keep",
        action="append",
        default=[],
        metavar="USERNAME",
        help="Keep ONLY these usernames (repeatable); delete every other user.",
    )
    parser.add_argument("--summary", action="store_true", help="Show per-user data counts and exit.")
    parser.add_argument("--allow-empty", action="store_true", help="Allow deleting every user.")

    sys.exit(asyncio.run(run(parser.parse_args())))


if __name__ == "__main__":
    main()
