# Day 15 Batch D Migration Acceptance

Date: 2026-11-05  
Migration: `c6d7e8f9a0b1_reporting_knowledge_artifacts.py`  
Previous revision: `b5c6d7e8f9a0`

## Safety

The migration test used only the guarded disposable PostgreSQL database
`devpilot_db_pytest_test`. The backend conftest refuses database names without the
`_test` suffix. No developer or production database was accessed.

## Executed sequence

1. Existing test schema upgraded to head by the guarded test harness.
2. Downgraded to `b5c6d7e8f9a0`.
3. Confirmed `workflow_report_artifacts` and `solution_knowledge` were removed.
4. Re-upgraded to head.
5. Confirmed both tables, foreign keys, indexes and uniqueness contracts.
6. Compared the existing workflow row count before downgrade, after downgrade and
   after re-upgrade; it remained unchanged.
7. Confirmed Alembic head `c6d7e8f9a0b1`.
8. A `finally` guard re-upgraded to head even on assertion failure.

Result: **PASS — 1 test**.

The migration is additive. Existing workflow, issue, plan, publication and event rows
are not updated or rewritten. Downgrade removes only the two new artifact tables.
