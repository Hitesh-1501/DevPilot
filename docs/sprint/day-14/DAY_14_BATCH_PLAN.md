# Day 14 Private Repository Implementation Plan

This plan preserves the existing FastAPI/service/repository/SQLAlchemy/PostgreSQL layers, Redis OAuth state/handoff, React/TanStack Query application, GitHub client abstraction, pinned-source workflow, isolated testing, and separately approved publication. Batch A performed no implementation.

## Decision gate before Batch B — resolved

The user must choose one reviewed authorization direction:

1. **Classic OAuth continuation:** identity-only sign-in remains default; an explicit optional flow requests broad `repo` access with clear disclosure. This is the smallest architectural change but is not fine-grained.
2. **GitHub App migration:** fine-grained repository selection and permissions with short-lived tokens. This is safer least-privilege architecture but is a material authentication/data-model scope expansion and must be separately authorized.

The approved choice is option 1, classic OAuth continuation with a separate explicit private authorization flow. Both options require encrypted token storage and account-scoped repository identity.

## Batch B — Discovery, OAuth access behavior, persistence, and frontend states

### Existing baseline

Identity-only classic OAuth; plaintext token; explicit `/user/repos` sync; account-filtered local list; visibility cards/filters; generic reconnect/error states.

### Required changes

- Add a separate explicit repository-access authorization/reconnect path; do not change identity-only login silently.
- Record non-secret granted-scope evidence and connection verification status; classify missing scope, revoked token, org approval, permission, rate limit, timeout, and unavailable repository.
- Encrypt GitHub OAuth tokens at rest with versioned external key configuration and safe migration/rotation behavior. Never return encrypted/plain token data through schemas.
- Migrate repository uniqueness from global `github_id` to `(github_account_id, github_id)` and make every identity lookup account-scoped.
- Make `/user/repos` intent explicit (`visibility=all`; owner/collaborator/org membership), preserve pagination, and surface truncation/partial sync.
- Reconcile missing repositories only after a complete authoritative sync; mark unavailable rather than destroy historical evidence.
- Add private/scope/org/revocation/rate-limit states to existing connection, repository access, permissions, and repository list UI.
- Invalidate account repository/action queries on reconnect or scope change; guard late responses by account identity.

### Expected files

- Backend: `core/config.py`, GitHub account/repository models, repositories, sync/account/OAuth services, auth/GitHub routes/schemas, error handlers, a new Alembic revision.
- GitHub abstraction: repository fetcher/client scope metadata helpers.
- Frontend: auth callback/reconnect utilities, onboarding repository API/store/pages, repository list/details, shared error copy.
- Focused backend/frontend tests and Batch B audit.

### Security risks

Incorrect encryption migration, loss of existing tokens, silent scope escalation, shared-repo ownership corruption, and deleting rows after a partial/rate-limited sync.

### Test strategy

- Unit: scope normalization, token encryption/decryption/version errors without logging plaintext, GitHub error classification, explicit list params, partial sync.
- Isolated PostgreSQL migration: existing account/repository/workflow history survives upgrade/downgrade/re-upgrade; same GitHub repo ID for two accounts; no cross-account list/search.
- API: identity-only account, private-enabled account, scope denied, org approval missing, revoked token, stale/unavailable row, rate limit, timeout, literal search, pagination.
- Frontend DOM/browser: optional authorization disclosure, cancel/deny, reconnect, partial sync, private badge, unavailable historical row, keyboard/focus/responsive states.

### Acceptance criteria

- Identity login still works without repository scope.
- Private access is impossible until explicitly granted and verified.
- Tokens are encrypted at rest and absent from logs/responses.
- Two users may independently sync the same authorized org repo without leakage/collision.
- Revoked/missing repositories cannot start new actions; historical evidence remains truthfully readable.
- No automatic duplicate sync/reconnect mutation.

### Dependencies/exclusions/stop condition

Depends on the authorization architecture and retention decision. Excludes issue/source/AI execution and publication changes. Stop after migration, discovery, and UI-state evidence; do not start Batch C if token or cross-account tests fail.

### Batch B execution status — 2026-10-29

**IMPLEMENTED — VERIFICATION PENDING.** Encryption, explicit OAuth, account-scoped identity, bounded truthful discovery, revoked-row safety gates and frontend recovery states are implemented. Synchronous security tests, frontend tests, lint, build, compilation and one-head inspection pass. Migration upgrade/downgrade, two-account persisted API isolation and authenticated browser OAuth remain blocked/not run. Batch C has not started.

## Batch C — Private issues, source access, AI analysis, and workflow integration

### Existing baseline

Owned repository checks, current-account clients, issue sync/comments, pinned source analysis/plan/run, bounded repository understanding, trusted coding originals, and isolated proposed-code workspaces.

### Required changes

- Introduce/reuse one server-side access guard that binds current user, GitHub account, repository row, required capability, and live verification evidence.
- Apply it at private issue sync/comments, source identity, tree/content reads, workflow start, coding trusted-original retrieval, and Testing Agent workspace verification.
- Keep local read-only history available, but block new actions after revoked access.
- Add private-provider disclosure and persist repository visibility, provider identifier, submitted data categories, pinned revision, and authorization evidence without storing duplicate raw prompt content.
- Prove sentinel private source/issue strings do not appear in logs, public errors, notifications, or unrelated account caches.
- When the source branch/SHA becomes unavailable or changes, fail closed and require a new analysis/plan approval; never rebind a saved plan silently.
- Provide accurate retry/reconnect/replan actions with immediate cache updates.

### Execution status — 2026-10-30

**IMPLEMENTED — PERSISTED AND BROWSER VERIFICATION PENDING.** The shared
account/repository boundary, private scope/current-access gates, explicit AI data
authorization/provenance, source-analysis binding, bounded errors and disclosure
UI are implemented. Frontend build/lint, Python compilation and diff checks pass.
The checked-in Python environment cannot run pytest; the older test environment
reproduced the known Windows async initialization hang. No approved isolated
PostgreSQL `_test` database or authenticated browser fixture was available, so
Batch C is not fully accepted. Batch D/E have not started.

### Expected files

- Backend issue/source identity/repository reader/analysis/plan/workflow services and routes, audit/provenance schemas/models only if required, error mapping.
- AI prompt/context boundary tests; no provider architecture replacement.
- Frontend issue analysis, plan, workflow/source/task/error panels and query invalidation.

### Security risks

Private content leakage to logs/provider, stale token use, cross-account cache reuse, fallback to stale originals, and changing approved scope without reapproval.

### Test strategy

- Deterministic GitHub fixtures for authorized private issues/comments/tree/content and 401/403/404/rate limit/timeouts.
- Two-account private repo/issue/source isolation.
- Pinned revision and changed/deleted branch failures.
- Provider fixture capturing exact bounded prompt categories; protected files excluded; no sentinel in log/API error.
- Persisted workflow tests for revoke-before-analysis, revoke-before-coding, retry-after-reconnect, and immutable historical run.
- Frontend/browser tests for disclosure, permission loss, replan, refresh/back-forward, and no execution on navigation.

### Acceptance criteria

- Every private GitHub read uses the authenticated owning account and verified repository identity.
- Private provider submission is explicit and auditable.
- Access loss blocks new work without erasing or fabricating historical evidence.
- Approved plan/task/source boundaries remain immutable.
- Isolated testing consumes only validated pinned inputs.

### Dependencies/exclusions/stop condition

Depends on all Batch B release blockers. Excludes remote writes and does not rerun resource-heavy Day 13 runner provisioning. Stop if any cross-account, protected-path, prompt-leakage, or source-rebinding test fails.

## Batch D — Secure branch and pull-request publication

### Existing baseline

Human review, explicit final approval, digest binding, TTL, permission/base-SHA verification, protected branch checks, exact commit/branch/content read-back, idempotent PR lookup, and reconciliation.

### Required changes

- Require the same account/repository access guard plus fresh live repository-level write verification before commit and before a PR-only resume.
- Distinguish token revocation, missing classic scope, org approval, repository write denial, branch protection, rate limit, timeout, and uncertain remote outcome using safe codes.
- Preserve committed evidence and require renewed approval where current contracts require it; never retry ambiguous writes automatically.
- Add private repository identity/visibility and current permission evidence to publication readiness without placing secrets in the approval digest or frontend.
- Invalidate approval if repository/account/source/proposal/documentation/testing/review binding changes.
- Verify user/account switching and foreign-run requests cannot construct a GitHub client or perform a write.

### Expected files

- Publication API/service/repository/schemas, GitHub publisher/error mapping, frontend publication workspace/recovery UI, deterministic publication tests.

### Security risks

Remote duplicate writes, wrong-account publication, stale permissions between commit and PR, losing partial remote evidence, and leaking private repo details in errors.

### Test strategy

- Pure mocked publisher tests for permission/revocation/rate limit/timeouts and ambiguous commit/PR responses.
- Isolated DB/API tests for two accounts, same repo ID, expired/stale approval, revoked access after approval, commit-succeeded/PR-failed resume, reconciliation, protected branch.
- Frontend DOM/browser tests for keyboard-safe approval, exact `PUBLISH`, account/run switching, disabled/retry states, and immediate persisted updates.
- No live GitHub write in normal suite.

### Acceptance criteria

- Readable private repo is never assumed writable.
- Every remote phase is bound to the approved account/repo/source/proposal and current permission.
- Cross-account and stale approvals fail before remote calls.
- Ambiguous outcomes reconcile rather than duplicate.
- Publication remains separately human-approved and never automatic.

### Dependencies/exclusions/stop condition

Depends on B and C. Excludes auto-merge, deployment, organization administration, and protected-branch bypass. Stop before any live write; Batch E owns separately approved live acceptance.

### Batch D execution status — 2026-10-31

**ACCEPTED for deterministic and isolated persisted scope.** Current private
scope/account access is required before publication mutations; PR-only resume
revalidates repository write permission, pinned base, protected/exact head and
known commit evidence; partial commit evidence survives failure; errors are
sanitized; and two-account same-repository publication isolation passes. Public
publication, approval expiry/digest, duplicate request and uncertain-outcome
regressions remain passing. No live GitHub write or authenticated browser pass
was performed. Stop after Batch D; Batch E remains not started.

## Batch E — Security regression, persisted integration, and approved live acceptance

### Existing baseline

Deterministic unit/API suites, isolated DB conventions, frontend Node/build/lint checks, and prior public workflow/browser evidence. Real private access is unverified.

### Required work

- Run the complete deterministic security/regression matrix in isolated PostgreSQL/Redis.
- Run migration upgrade/downgrade/re-upgrade and verify one Alembic head.
- Verify account A/B cache, database, workflow, AI provenance, and publication isolation.
- With separate user authorization, use a designated disposable private test repository and a test organization policy where possible.
- Browser-test OAuth consent/denial, private discovery/search/configuration, issue/analysis/plan/workflow, access revocation, reconnect, and publication readiness at 1440/1024/768/390.
- A real private branch/PR write requires a second explicit authorization. Without it, publication remains deterministic-only and is reported as such.
- Preserve Day 13 deferred acceptance items; do not claim Java/Kotlin runner or authenticated Testing Agent acceptance unless separately completed.

### Expected files

Primarily tests, fixtures, runbooks, and Day 14 acceptance reports. Product changes are limited to regressions actually reproduced and must include focused tests.

### Security risks

Using the wrong account/repository/database, leaking screenshots/logs, accidental remote write, rate-limit impact, and overstating mocked verification.

### Test strategy

- Exact pass/fail/not-run/blocked ledger for unit, API, DB, migration, frontend, browser, and optional live checks.
- Sanitize repository names, code, tokens, issue bodies, and screenshots in retained evidence.
- Verify no remote write occurs during read-only acceptance.

### Acceptance criteria

- All P0/P1 Day 14 risks have executed evidence or an explicit blocked verdict.
- Private discovery, issue/source reads, AI disclosure, workflow identity, revocation, cross-account denial, and UI recovery pass.
- Live evidence is clearly separated from fixtures.
- No unresolved P0/P1 authorization/data-leakage issue remains.
- Final verdict is FULL, PARTIAL, BLOCKED, or FAIL—not inferred from builds alone.

### Dependencies/exclusions/stop condition

Requires a dedicated test DB/Redis and separately approved private test account/repository for live checks. No production/dev DB, paid AI, unrelated repository, merge, deployment, or automatic publication. Stop after Day 14 acceptance; do not begin Day 15.

## Planned order and gates

`Authorization decision → token/identity migration → discovery/revocation UI → private issue/source/AI boundaries → workflow integration → publication safeguards → isolated + approved live acceptance`

No later batch may compensate for a failed earlier authorization or cross-account gate.

## Batch E execution status — 2026-10-31

**PARTIAL ACCEPTANCE.** The full isolated backend suite passed 711 tests with 43
explicit skips; the frontend suite passed 177 tests; production build, ESLint,
Python compilation, migration rollback/re-upgrade, one Alembic head and diff
checks passed. Fixture-backed in-chat browser acceptance confirmed private
repository/issue rendering and the provider disclosure boundary.

Full acceptance is withheld: the user did not identify and authorize an exact
disposable live private GitHub repository/account, and the browser surface did
not support the complete 1440/1024/768/390 matrix. No live AI or GitHub write was
performed. Day 14 stops here; do not begin Day 15 automatically.

## Batch B.1 gate update — 2026-10-30

The security-critical Batch B database gate is now satisfied: the isolated
migration, controlled rollback, encrypted credential conversion/rotation,
two-account shared-repository constraint and persisted ownership suites pass.
Deterministic OAuth, sync, workflow and frontend suites also pass after fixing
the reproduced issue-sync account-variable regression.

Batch B remains **PARTIALLY ACCEPTED**, not fully accepted, because no live
private GitHub authorization or authenticated responsive-browser run occurred
and the checked-in backend venv is incomplete. Batch C was not started by this
verification pass. Before Batch C implementation, preserve those pending items
as explicit acceptance debt rather than treating mocked OAuth as live proof.
