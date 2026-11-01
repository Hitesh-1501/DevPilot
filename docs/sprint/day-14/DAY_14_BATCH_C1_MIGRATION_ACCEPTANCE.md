# Day 14 Batch C.1 — Migration Acceptance

Migration: `f3a4b5c6d7e8`  
Database: `devpilot_day14_c1_test` (dedicated disposable PostgreSQL)  
Verdict: **PASS**

## Safety controls

- Confirmed database identity as `devpilot_day14_c1_test` before DDL/DML.
- Used a newly created isolated PostgreSQL container on port `55433`.
- Used a separate Redis container/database (`56380/15`).
- Did not connect to `devpilot_db` or any user development/production database.
- Inserted synthetic records only.

## Round-trip procedure and results

1. Upgraded the empty disposable database to predecessor `e2f3a4b5c6d7`.
2. Inserted deterministic legacy fixtures for two users/accounts/repositories,
   one issue, one completed analysis, one approved engineering plan and one
   workflow run. The two account rows intentionally used independent ownership.
3. Recorded fixture IDs, the private issue sentinel and the 40-character pinned
   source revision.
4. Upgraded to `f3a4b5c6d7e8`.
5. Inserted account A and account B authorization rows and bound A's analysis to
   A's authorization.
6. Verified table shape, nullability, foreign keys and indexes.
7. Downgraded to `e2f3a4b5c6d7`; confirmed the authorization table and analysis
   FK column were removed while issue/analysis/plan/workflow fixtures and pinned
   source evidence remained.
8. Re-upgraded to head and confirmed the final schema matches the ORM contract.

## Final schema evidence

- Alembic version/head: `f3a4b5c6d7e8` (single head).
- `issue_analyses.private_ai_authorization_id`: present and nullable.
- `private_ai_data_authorizations.id`: non-null primary key.
- `user_id`, `github_account_id`, `repository_id`: non-null.
- Foreign keys target `users`, `github_accounts` and `repositories`.
- Indexes present:
  - `ix_private_ai_data_authorizations_user_id`
  - `ix_private_ai_data_authorizations_github_account_id`
  - `ix_private_ai_data_authorizations_repository_id`
  - primary-key index
- Existing issue, analysis, engineering-plan and workflow records survived the
  downgrade/re-upgrade round trip.

## Ownership and rejection evidence

- Authorization rows for two separate accounts persisted independently.
- API tests prove authorization IDs are bound to exact user/account/repository
  identity.
- A foreign authorization ID is rejected with HTTP 403 and
  `PRIVATE_AI_AUTHORIZATION_INVALID` before provider/client work.
- Repeated acceptance for the same binding converges on one record.

## Result

Upgrade, downgrade, re-upgrade, preservation, ownership and foreign-ID rejection
all passed. No live GitHub or AI provider operation was performed.
