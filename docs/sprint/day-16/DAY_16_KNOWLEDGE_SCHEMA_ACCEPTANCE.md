# Day 16 Knowledge Schema Acceptance

Date: 2026-11-05  
Migration: `d7e8f9a0b1c2_solution_knowledge_foundation.py`  
Database: guarded disposable PostgreSQL `devpilot_db_pytest_test`

## Change set

The migration extends `solution_knowledge` without replacing or rewriting legacy
records.

| Column | Type | Null/default | Purpose |
|---|---|---|---|
| `issue_id` | UUID FK | nullable | Evidence-linked issue reference |
| `review_decision_id` | UUID FK | nullable | Human review provenance |
| `publication_id` | UUID FK | nullable | Published terminal evidence |
| `schema_version` | integer | non-null, legacy default 1 | Legacy/new contract discrimination |
| `issue_context` | JSONB | non-null, `{}` | Bounded issue identity/context |
| `solution_summary` | text | nullable | Approved solution; null for legacy rows |
| `lessons_learned` | JSONB | non-null, `[]` | Bounded typed lessons |
| `provenance` | JSONB | non-null, `[]` | Evidence IDs, versions and digests |

`issue_id`, `review_decision_id` and `publication_id` use `ON DELETE SET NULL` for
local reference safety. Existing workflow/repository/account/report foreign keys and
their cascade behavior are unchanged. An index was added for `issue_id`.

## Round-trip evidence

Two migration tests passed:

1. Downgrade from head to the revision before Day 15 reporting, verify report and
   knowledge tables are removed without changing workflow rows, then upgrade to head
   and verify tables, unique constraints, indexes, all foreign keys and the single
   expected Alembic head.
2. Create a deterministic legacy-style knowledge row, downgrade only the Day 16
   migration to `c6d7e8f9a0b1`, verify its original title, summary and evidence digest
   remain, re-upgrade to head, and verify the row receives schema version 1 plus the
   safe `{}`, null, `[]`, `[]` defaults.

Result: **2 passed**, no failures. The final Alembic head is
`d7e8f9a0b1c2` and there is exactly one head.

## Data and rollback assessment

- Upgrade is additive and does not backfill guessed issue, solution or lesson data.
- Legacy rows are not falsely upgraded to schema version 2.
- Downgrade removes only the new Day 16 columns, foreign keys and index.
- Existing summary/keyword behavior survives downgrade.
- No developer or production database was accessed or migrated.

## Acceptance verdict

**PASS** for upgrade, downgrade, re-upgrade, ORM alignment and legacy record
preservation in the isolated PostgreSQL test environment.

