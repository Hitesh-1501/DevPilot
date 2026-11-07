# Final Stabilization Batch D2 - Persistence, GitHub and Recovery Audit

## Verdict

**PASS for deterministic, persisted and mocked-GitHub scope. Overall live
GitHub acceptance remains PARTIAL.**

One data-integrity defect was confirmed and corrected: repository synchronization
could not clear nullable GitHub metadata. No workflow, approval, publication,
reporting, knowledge, schema or migration defect was reproduced.

## Baseline and safety

- Branch: `codex/final-stabilization-release`
- Starting revision: `2bf1d5c`
- Existing uncommitted Batch D1 documentation was preserved.
- PostgreSQL use was restricted by the suite to a database ending in `_test`.
- Redis used the suite's isolated test database.
- AI and GitHub providers were deterministic/mocked.
- No live GitHub write, paid AI call, development database mutation, migration,
  commit, push, merge or deployment occurred.
- Private Knowledge Base ingestion/reuse remains disabled pending policy approval.

## Confirmed defect and correction

### D2-001 - Removed GitHub metadata remained stale

`RepositorySyncService` correctly passed GitHub's nullable `description`,
`language` and parsed `updated_at` values to `RepositoryRepository.update`.
However, the repository method used `None` both for "field omitted" and "clear
this nullable column." Its `is not None` checks consequently retained an old
description or language after GitHub removed it.

Correction:

- added a private sentinel to distinguish an omitted update argument from an
  explicit GitHub `null`;
- nullable fields now clear when the synchronization payload explicitly contains
  `None` while callers that omit the field still preserve the saved value;
- added a persisted regression that creates metadata and then verifies a later
  GitHub synchronization clears it on the same repository row.

No database migration was required because the affected columns were already
nullable.

## Persistence and integrity findings

### Analyses, plans and approvals

- Issue analyses and engineering plans are append-only records linked by foreign
  keys to their issue/analysis.
- Analysis and plan output is validated before a completed status is persisted;
  provider/validation failures remain saved failures.
- Issue-level locking serializes analysis/plan generation and plan decisions.
- A plan decision is unique per plan and binds actor, decision, rationale,
  source identity and the exact plan digest. Stale/superseded plans cannot start
  a workflow.
- Completed persisted outcomes survive new sessions and are read without creating
  an AI client.

### Workflow runs, events and attempts

- A workflow run binds repository, issue and approved plan through foreign keys
  and stores the immutable task/source snapshot digest.
- Concurrent starts serialize on the plan row and reuse the existing open run.
- `WorkflowExecutionAttempt` enforces one active attempt per run and unique
  `(run, kind, request_id)` replay identity.
- Claims are committed before provider/runner work; no long workflow-row lock is
  retained across the external operation.
- Compare-and-save checks attempt ownership after work completes. Cancellation,
  a newer attempt or an expired lease prevents a late worker from overwriting the
  authoritative state.
- Events have unique sequence and replay keys. Failure history is retained while
  the latest saved task/stage outcome remains authoritative.
- Legacy lifecycle rows are interpreted through compatibility rules rather than
  rewritten.

### Reports and Knowledge Base

- Report artifacts are unique by workflow/evidence digest and workflow/version.
- Concurrent duplicate report creation resolves to the existing evidence-bound
  artifact.
- Knowledge records are unique per repository/report and bind the workflow,
  report, repository, account, review/publication identities and evidence digest.
- Stale evidence is rejected; unavailable/foreign repositories are excluded.
- Migration round trips preserved workflow rows and legacy knowledge/analysis
  fields, and restored the single current head.

## GitHub integration findings

### OAuth and credentials

- OAuth state and callback handoff use atomic Redis consumption and expiry.
- GitHub access tokens use the existing AES-GCM envelope and key ID. Legacy
  plaintext, missing-key, wrong-key and revoked states fail closed with explicit
  recovery categories; permanent plaintext fallback remains disabled.
- Private access requires the currently granted `repo` scope and connected-account
  provenance. Read access never implies publication permission.

### Discovery, issues and source reads

- Repository identity is unique per GitHub account, allowing two users to retain
  isolated rows for the same GitHub repository ID.
- Synchronization is user-triggered, bounded to 20 pages of 100, and account
  scoped. Only a complete first-page-to-end traversal marks unseen rows
  unavailable; partial/rate-limited syncs preserve stored rows.
- Authentication, permission, rate-limit, timeout/connection and GitHub 5xx
  failures are classified separately and exposed through sanitized messages.
- Repository/issue/source APIs enforce current ownership and availability.
- Workflow and publication read the approved branch and exact 40-character source
  SHA. Changed, missing, stale or inaccessible sources fail closed.

### Publication and recovery

- Publication rechecks connected-account ownership, private scope, repository
  availability, write permission, base SHA, target branch and branch protection.
- The proposal, source, testing evidence, review and documentation are bound into
  a separate approval digest.
- Concurrent execute requests permit one remote writer. A verified commit is
  retained across PR failure and PR-only retry rechecks permissions and branch
  identity.
- Timeouts with an uncertain remote mutation become `needs_reconciliation`;
  they are not automatically replayed. Reconciliation accepts only exact remote
  commit/file/PR evidence.
- Duplicate open PR lookup is performed before PR creation. Publication never
  starts automatically and still requires the existing explicit human approval
  and `PUBLISH` confirmation.

## Verification ledger

| Check | Result |
| --- | --- |
| Full frontend Node suite | PASS - 197 passed, 0 failed, 0 skipped |
| Focused D2 persistence/OAuth/GitHub/workflow/publication/migration group | PASS - 214 passed, 0 failed, 9 deselected |
| New repository-null synchronization regression | PASS - 3 service tests, including the new case |
| Full post-fix backend suite excluding Docker/live-GitHub markers | PASS - 757 passed, 24 skipped, 19 deselected |
| Migration round-trip tests | PASS - 3 tests, included in focused/full runs |
| Frontend production build | PASS - 2,095 modules; existing chunk-size advisory only |
| ESLint | PASS - 0 errors |
| Python compilation | PASS |
| Alembic heads | PASS - one head `e8f9a0b1c2d3` |
| Live OAuth/repository/source checks | NOT RUN - prohibited |
| Live branch/commit/PR and reconciliation | NOT RUN - prohibited |

The backend run retained 16 non-failing warnings: seven Pydantic dependency
deprecations and existing `AsyncMock` await warnings in GitHub fetcher tests.
They are recorded as test-harness maintenance, not hidden or counted as failures.
The checked-in/local `backend/.venv` does not contain an executable pytest
installation, so the guarded suite ran with the available system Python 3.13
environment. The test conftest still enforced `_test` PostgreSQL and isolated
Redis before importing the application.

## Files changed

- `backend/app/repositories/repository_repository.py`
- `backend/app/tests/services/test_repository_sync_service.py`
- `docs/sprint/final-stabilization/FINAL_BATCH_D2_PERSISTENCE_GITHUB_AUDIT.md`
- `docs/sprint/final-stabilization/FINAL_BATCH_D2_DATA_INTEGRITY_MATRIX.md`
- `docs/sprint/final-stabilization/FINAL_BATCH_D2_GITHUB_RECOVERY_MATRIX.md`
- `docs/sprint/final-stabilization/FINAL_STABILIZATION_PLAN.md`

## Remaining acceptance requirements

1. Live GitHub OAuth consent, organization restrictions, scope changes, rate
   limits and repository revocation require a designated disposable account.
2. Actual remote branch/commit/PR/reconciliation requires separate explicit
   write authorization and a disposable repository.
3. Authenticated browser recovery and account-switch acceptance remains separate
   from these API/component tests.
4. A process interruption during the analysis/planning provider call rolls back
   that request transaction and is retryable, but those pre-workflow stages do
   not use the workflow-attempt lease model. No corrupt committed state was
   reproduced; production process-crash observability remains unverified.
5. Private Knowledge Base retention/reuse remains blocked by policy.

Mock and persisted tests are not presented as live GitHub acceptance.
