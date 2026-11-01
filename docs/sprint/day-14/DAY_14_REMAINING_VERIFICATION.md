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

- Batch E final acceptance and retention/deletion policy decision.

## Batch D acceptance update — 2026-10-31

Completed with deterministic/mock GitHub and isolated PostgreSQL/Redis evidence:

- private publication scope/account/ownership gating;
- same private GitHub repository ID across two isolated user accounts;
- foreign-run denial before GitHub client construction;
- current write/base/head/commit verification for PR-only resume;
- revocation after approval and after a known commit;
- safe committed-evidence preservation, idempotency and reconciliation;
- sanitized error classification and minimal frontend recovery guidance;
- public publication and prior Day 14 security regressions.

Still pending for Batch E or a separately authorized acceptance pass:

1. Authenticated browser verification of private publication recovery, run/account
   switching, responsive behavior and keyboard flow.
2. Live private OAuth/org-policy verification using a designated disposable
   account/repository.
3. A real private branch/commit/PR only with a second explicit remote-write
   authorization; it was prohibited and not run in Batch D.
4. The reviewed retention/deletion decision for persisted private artifacts
   after GitHub access loss.

## Batch E closure update — 2026-10-31

Completed:

- B/C migration upgrade, downgrade, unsafe-rollback refusal and re-upgrade on a
  dedicated PostgreSQL test database;
- complete backend regression (711 passed, 43 skipped) and frontend regression
  (177 passed), build, lint, compilation and single-head checks;
- authenticated fixture-browser discovery/search, private issue/detail and
  private-provider disclosure verification.

Still pending:

1. Explicitly authorized live read-only acceptance against a named disposable
   private account/repository, including OAuth granted scope, organization
   policy, branch/tree/bounded source, issue/comment, rate-limit and reconnect.
2. Exact 1440/1024/768/390 authenticated browser acceptance, account switching,
   revocation recovery and publication-ready keyboard/focus flow.
3. Any real private branch/commit/PR exercise, only after a second authorization
   identifying the repository and allowed writes.
4. Product/privacy approval of the proposed bounded retention and deletion
   workflow for raw private artifacts after access loss.
5. Day 13 Java/Kotlin runner and authenticated Testing Agent acceptance, still
   deferred due the previously recorded resource constraint.

Final Day 14 status is **PARTIAL ACCEPTANCE**, not full acceptance.

