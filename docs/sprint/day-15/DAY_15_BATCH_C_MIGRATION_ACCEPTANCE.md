# Day 15 Batch C Migration Acceptance

Date: 2026-11-05  
Migration: `b5c6d7e8f9a0_orchestration_evidence_consistency.py`  
Predecessor: `a4b5c6d7e8f9`

## Safety boundary

- Dedicated database: `devpilot_day15_c_20261105_test`
- The verifier refuses databases that do not end in `_test` and known development
  names.
- No development/production database, GitHub resource or provider was mutated.

## Executed acceptance

1. Created the newly named disposable database.
2. Upgraded the full chain to `a4b5c6d7e8f9`.
3. Inserted linked legacy account/repository/issue/analysis/plan/workflow/event rows.
4. Upgraded to `b5c6d7e8f9a0`.
5. Verified `engineering_plan_decisions`, its plan/user foreign keys, indexes and
   one-decision-per-plan uniqueness.
6. Verified nullable `workflow_events.event_key` and unique run/key constraint.
7. Verified the legacy event retained a null key and all legacy rows remained.
8. Downgraded to `a4b5c6d7e8f9`; verified the new table/column were removed while
   legacy evidence remained.
9. Re-upgraded to head and verified one Alembic version row at
   `b5c6d7e8f9a0`.

Result: **PASS**.

Repeatable guarded verifier:
`backend/scripts/verify_day15_c_migration.py`

