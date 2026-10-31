# Day 14 Remaining Verification

## Batch B/B.1 carry-forward

- Validate the project backend virtual environment or recreate it from the
  reviewed lock/requirements; the checked-in environment cannot execute pytest.
  The older `.venv-section-06-1` has pytest but reproduced the known Windows
  async initialization hang before producing collection output.
- Perform explicitly authorized live private OAuth/repository acceptance with a
  designated test account/repository. Do not use personal private repositories.
- Complete authenticated browser recovery/account-switch verification.

## Batch C.1 acceptance update — 2026-10-30

The C.1 deterministic/persisted gates now pass:

- `f3a4b5c6d7e8` upgrade/downgrade/re-upgrade passed in the dedicated
  `devpilot_day14_c1_test` database with isolated Redis.
- Persisted disclosure, account/repository/provider binding, duplicate
  acceptance, foreign authorization rejection and two-account isolation pass.
- Focused issue, source-identity, plan, workflow, coding/testing and leakage
  regressions pass with mocked providers.
- Captured-log/API/saved-diagnostic sentinel checks pass.

Still pending (not C.1 blockers):

1. Authenticated fixture-browser acceptance at 1440, 1024, 768 and 390 px: disclosure required,
   accepted, duplicate click prevention, reconnect, historical read-only state,
   keyboard focus and account switching.
2. Separately authorized live checks for issues-disabled, organization approval,
   rate-limit and reconnect behavior. Never infer these from a generic 404.

## Future work (not started)

- Batch D private publication error/recheck enhancements and persisted negative
  cross-account publication test.
- Batch E final acceptance and retention/deletion policy decision.

