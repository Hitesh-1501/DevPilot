# Day 15 Batch B.2 Migration Acceptance

Date: 2026-11-04  
Migration: `a4b5c6d7e8f9_workflow_lifecycle_execution_attempts.py`  
Predecessor: `f3a4b5c6d7e8`

## Safety boundary

- Dedicated database: `devpilot_b2_lifecycle_20261104_test`
- The script refuses names that do not end in `_test` and refuses known
  development names.
- No development/production database, Redis data, GitHub or AI provider was
  mutated.

## Executed sequence

1. Created the newly named empty `_test` database.
2. Upgraded the full chain to `f3a4b5c6d7e8`.
3. Inserted a deterministic linked user/account/repository/issue/analysis/plan
   and legacy completed workflow fixture.
4. Upgraded to `a4b5c6d7e8f9`.
5. Verified seven nullable milestone columns.
6. Verified `workflow_execution_attempts`, its workflow FK, active-owner and
   request-id uniqueness definitions through the migrated schema/model.
7. Verified the legacy workflow status/context were unchanged.
8. Downgraded to `f3a4b5c6d7e8`; verified the table and seven columns were
   removed and the fixture remained unchanged.
9. Re-upgraded to head; verified fixture preservation and exactly one Alembic
   head/version row (`a4b5c6d7e8f9`).

Result: **PASS**.

The repeatable guarded command is implemented in
`backend/scripts/verify_day15_b2_migration.py`; it requires an explicitly named
dedicated `_test` database through `B2_MIGRATION_DATABASE`.

