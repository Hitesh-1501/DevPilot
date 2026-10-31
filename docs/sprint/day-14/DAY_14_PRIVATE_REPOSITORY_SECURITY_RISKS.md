# Day 14 Private Repository Security Risks

This register is based on the active Day 14 baseline. No exploit, real private data fetch, remote write, or database mutation was performed.

| ID | Severity | Finding and consequence | Evidence | Required control / acceptance evidence | Target |
|---|---|---|---|---|---|
| D14-R01 | P0 | GitHub OAuth token is stored as plaintext. Database disclosure would grant the token's GitHub capabilities, which become materially broader with private `repo` access. | `GitHubAccount.access_token: Text`; client reads directly | Versioned authenticated encryption at rest using external key material; migration round trip; no plaintext in responses/logs/backups; rotation and failure tests | B |
| D14-R02 | P0 | The current OAuth scopes (`read:user,user:email`) cannot provide private repository access. Enabling UI without a separate authorization contract would be false and unsafe. | `Settings.GITHUB_OAUTH_SCOPES`; authorization URL builder | Keep identity login; explicit optional repository authorization; record/verify granted scopes; user denial remains usable; no silent scope expansion | B |
| D14-R03 | P1 | Classic OAuth `repo` is broad private read/write access, not least-privilege read-only access. | GitHub OAuth scope model | Explicit disclosure and opt-in; repository-level permission checks; architecture decision if GitHub App fine-grained access is required | B/decision |
| D14-R04 | P0 | Global repository `github_id` uniqueness conflicts with account ownership. Multiple DevPilot users authorized to the same org/shared repo cannot each own a row; a second sync can update metadata on the first row. | model unique constraint, global lookup in sync service | Unique `(github_account_id, github_id)`; account-scoped lookup; preserving migration; shared-repo/cross-account tests; historical FK integrity | B |
| D14-R05 | P1 | Revoked/removed private repositories remain in the local repository list because sync never tombstones/removes missing rows. This leaks stale private metadata and permits confusing local navigation. | sync only upserts | Reconcile only after a complete non-truncated sync; mark unavailable with reason/time; retain historical links separately; no deletion on partial/rate-limited sync | B |
| D14-R06 | P1 | Granted scopes, token status, org approval, and last successful verification are not persisted. Missing scope and revocation cannot be diagnosed reliably. | account model/service/client | Store non-secret scope/status evidence; validate response headers/current-user/repo access; safe reconnect state machine | B |
| D14-R07 | P1 | Private issue/source excerpts can be sent to the configured LLM using the same flow as public content without a private-specific disclosure/evidence record. | issue analysis and repository reader/prompt pipeline | Explicit disclosure before first private provider submission; persist provider/data-category/visibility/source revision; preserve human approval; no provider call on mere navigation | C |
| D14-R08 | P1 | Log/error redaction is not proved end-to-end for private source/issue content. Shared GitHub errors are sanitized, but arbitrary service/provider exception paths need tests. | exception handlers and activity/error persistence | Structured safe public errors; bounded diagnostics; tests with sentinel secret/source strings proving absence from logs/API/activity | C/E |
| D14-R09 | P1 | Access can be revoked mid-analysis/workflow. New reads fail, but pending work and UI do not consistently invalidate or explain the next safe action. | live source reads and persisted historical evidence | Fresh access verification at reads; fail closed; never fall back to guessed/stale original; historical evidence clearly labeled; replan/reapprove when source identity changes | C |
| D14-R10 | P1 | Persisted private artifacts (issues, summaries, paths, original/proposed content, diffs, events) have no documented retention/deletion policy after GitHub access loss. | database models/workflow history | Product decision; account/repo deletion behavior; ownership-isolated cleanup; retain required audit metadata without silently retaining unnecessary source | B/C decision |
| D14-R11 | P1 | Private publication errors are collapsed into generic `GITHUB_PUBLICATION_FAILED`, weakening revocation/rate-limit/permission recovery and auditability. | publication service catch block | Stable safe codes for auth, org approval, permission, rate limit, timeout, uncertain outcome; preserve remote evidence | D |
| D14-R12 | P1 | A `changes_committed` retry proceeds to PR creation without an explicit fresh readiness diagnostic. GitHub still enforces permission, but the application does not preflight or guide the user precisely. | publication resume path | Recheck current repository/PR permission and branch binding before PR request; preserve idempotency and committed evidence | D |
| D14-R13 | P1 | Cross-account private publication denial is architecturally expected but lacks a dedicated persisted API test covering two users with access to the same repository identity. | ownership patterns; missing scenario | Isolated DB/API test with two accounts and same GitHub repository ID; no client creation/write for foreign run | D/E |
| D14-R14 | P2 | Repository sync relies on `/user/repos` default visibility/affiliation rather than encoding intended owned/collaborator/org-member coverage. | repository fetcher params | Explicit `visibility=all` + affiliation; request-contract tests; ensure no unauthorized repository can appear | B |
| D14-R15 | P2 | Sync silently caps at 2,000 repositories. Missing repositories may be mistaken for access loss or complete sync. | `MAX_SYNC_PAGES=20`, response lacks partial flag | Return complete/partial state and safe continuation; never tombstone on truncated sync | B |
| D14-R16 | P2 | Issue-read capability is inferred from `pull`; repository issues can be disabled and endpoint access may differ. | permissions route | Represent metadata/code/issues/branches/write independently based on actual API evidence and repository features | B/C |
| D14-R17 | P2 | GitHub rate-limit reset data is collected but not consistently propagated to user-facing recovery. | `GitHubClient.last_rate_limit` | Sanitized retry-at metadata; no automatic retries for sync/publication mutations; deterministic clock tests | B/D |
| D14-R18 | P2 | Private repositories with enterprise `internal` visibility are not represented by the `public|private` filter/model contract. | visibility derivation from boolean `private` | Explicitly exclude/internal-defer or extend only with approved enterprise scope and fixtures | Later/explicit exclusion |
| D14-R19 | P2 | Cached account data could outlive access changes until sync/read. Existing account cache clearing handles identity changes but not GitHub authorization changes. | React Query/local DB behavior | Invalidate repository/issue/workflow action queries on reconnect/scope change; do not delete historical evidence; late response account guards | B/C |
| D14-R20 | P2 | Async GitHub publication/fetcher tests did not complete in this managed Windows executor; live and persisted private paths have no Batch A execution proof. | verification log | Run deterministic suites in the approved local environment; isolated PostgreSQL/Redis; then separately approved private fixture/browser acceptance | E |

## Batch C implementation update — 2026-10-30

- **D14-R07: IMPLEMENTED — PERSISTED VERIFICATION PENDING.** Explicit private
  provider disclosure and account/repository/provider-bound provenance now gate
  analysis, planning and workflow start. Migration/API acceptance is blocked.
- **D14-R08: PARTIAL.** GitHub errors are bounded and private comments/source
  payloads are not copied into logs or errors. Executed captured-log sentinel
  coverage remains pending because pytest is unavailable.
- **D14-R09: IMPLEMENTED — INTEGRATION VERIFICATION PENDING.** New remote issue,
  source and execution paths require current availability/private scope, while
  owner history remains readable. Persisted mid-run revocation tests are pending.
- **D14-R10 remains DEFERRED** pending a reviewed retention/deletion decision.
- Batch D risks R11–R13 were not changed.

## Release-blocking controls

Private support must not be advertised as complete until D14-R01, R02, R04, R05, R06, R07, R08, R09, R11, and R13 have passing deterministic/persisted evidence. Live acceptance must use a designated private test repository and must be explicitly authorized; it is not replaced by mocks or source inspection.

## Explicit non-goals

- organization administration or changing an organization's OAuth policy;
- arbitrary owner/repository lookup outside the authenticated account's accessible list;
- auto-expanding OAuth permissions;
- automatic publication, merge, or protected-branch bypass;
- a new secrets manager embedded in application source;
- rerunning Day 13 resource-heavy language-image provisioning;
- retention/deletion behavior without a reviewed product decision.

## Batch B status ledger — 2026-10-29

| Risk | Status | Batch B evidence / remaining gate |
|---|---|---|
| D14-R01 | IMPLEMENTED — VERIFICATION PENDING | AES-GCM keyring, backend-only accessor and staged migration exist; disposable DB conversion not run. |
| D14-R02 | IMPLEMENTED — VERIFICATION PENDING | Identity scopes unchanged; explicit purpose/user/account-bound private OAuth verifies returned `repo`. |
| D14-R03 | RESOLVED (disclosure control) | UI explicitly warns classic `repo` is broad; GitHub App migration remains a separate decision. |
| D14-R04 | IMPLEMENTED — VERIFICATION PENDING | Composite uniqueness and account-scoped lookups implemented; persisted two-account test blocked. |
| D14-R05 | IMPLEMENTED — VERIFICATION PENDING | Only complete authoritative sync marks absent rows unavailable; partial/failure paths preserve history. |
| D14-R06 | IMPLEMENTED — VERIFICATION PENDING | Scope, status, access/sync timestamps and safe error category persisted. |
| D14-R07 | DEFERRED | Batch C provider disclosure/provenance scope. |
| D14-R08 | DEFERRED | Batch C/E end-to-end private sentinel leakage evidence. |
| D14-R09 | IMPLEMENTED — VERIFICATION PENDING | New issue/workflow/coding/post-change/publication mutations reject unavailable repositories; deeper service/read checks remain Batch C/D. |
| D14-R10 | DEFERRED | Retention/deletion requires separately reviewed privacy decision. |
| D14-R11 | DEFERRED | Batch D publication error classification. |
| D14-R12 | DEFERRED | Batch D fresh publication recheck. |
| D14-R13 | BLOCKED | Requires isolated two-account PostgreSQL/API test. |
| D14-R14 | RESOLVED | `/user/repos` request explicitly uses `visibility=all` and approved affiliations. |
| D14-R15 | IMPLEMENTED — VERIFICATION PENDING | Complete/partial response and explicit continuation implemented; no tombstone on continuation/partial. |
| D14-R16 | DEFERRED | Fine-grained issues capability evidence remains Batch C. |
| D14-R17 | IMPLEMENTED — VERIFICATION PENDING | Stable rate-limit category and user-controlled retry; reset timestamp propagation remains later refinement. |
| D14-R18 | DEFERRED | Enterprise internal visibility remains explicitly out of scope. |
| D14-R19 | IMPLEMENTED — VERIFICATION PENDING | Callback returns to fresh repository selection; sync refreshes account/list state and clears unavailable selection. Authenticated browser account-switch test pending. |
| D14-R20 | BLOCKED | Managed Windows async pytest remains unavailable; focused synchronous tests pass. |

## Batch B.1 evidence update — 2026-10-30

- **D14-R01: RESOLVED for deterministic/persisted Batch B scope.** AES-GCM,
  encrypted-only conversion, nonce uniqueness, tamper/wrong-key rejection,
  rotation, interruption rollback and secret-safe output passed with synthetic
  credentials in the disposable database.
- **D14-R02: RESOLVED for mocked authorization contract.** Identity scopes stay
  narrow; explicit private authorization is purpose/user/browser/account bound
  and missing granted `repo` is rejected. Live GitHub consent remains not run.
- **D14-R04: RESOLVED.** Migration and persisted API evidence prove independent
  account A/B rows for one GitHub repository ID and same-account duplicate
  rejection without reassigning A's row.
- **D14-R05/R06/R09/R15/R17/R19: PARTIAL.** Persisted state, authoritative
  reconciliation, unavailable mutation gates and deterministic UI/API tests
  pass. Live revocation/org-policy and authenticated account-switch/browser
  evidence remain pending.
- **D14-R13: PARTIAL.** Two-account repository/issue/workflow ownership suites
  pass; the dedicated same-identity private publication negative case remains
  Batch D.
- **D14-R20: RESOLVED for deterministic async suites.** Tests pass outside the
  managed network sandbox; the checked-in backend virtual environment is still
  incomplete and requires reviewed reconstruction.

Deferred Batch C/D risks and retention/architecture decisions are unchanged.

## Batch C.1 verification update — 2026-10-30

- **D14-R07: RESOLVED for deterministic/persisted scope.** Explicit disclosure
  is stored once, bound to user/account/repository/provider and required before
  external-provider analysis. Foreign IDs and missing disclosure fail before
  provider work. Live provider/private GitHub acceptance remains not run.
- **D14-R08: RESOLVED for deterministic scope.** Synthetic private comment,
  source/provider and token sentinels are absent from captured logs, API errors,
  foreign-account responses and persisted workflow diagnostics.
- **D14-R09: RESOLVED for C.1 deterministic scope.** Current private access is
  required for new issue/workflow work, missing scope fails closed, and owned
  unavailable history remains readable. Live mid-run revocation remains pending.
- **D14-R20: RESOLVED for C.1 execution.** The dedicated PostgreSQL/Redis test
  environment executed the migration and focused async API suites successfully.
- **D14-R10 remains DEFERRED.** Retention/deletion needs a separate product
  decision. Batch D risks D14-R11–R13 were not changed.

## Batch D verification update — 2026-10-31

- **D14-R11: RESOLVED for deterministic/persisted scope.** Publication now
  stores stable sanitized auth, scope, permission, protection, rate-limit,
  connection, source-drift and branch-mismatch codes. Synthetic provider/private
  sentinels are absent from saved/user-facing messages.
- **D14-R12: RESOLVED.** Every PR-only resume rechecks current write permission,
  pinned base SHA, exact head branch/protection and the saved commit SHA. Known
  commit evidence is preserved and the commit mutation is not repeated.
- **D14-R13: RESOLVED.** Two isolated users can own rows for the same private
  GitHub repository ID; a foreign publication request is denied before GitHub
  client construction.
- Existing public publication, approval expiry/binding, idempotency and uncertain
  remote-outcome regressions pass. Live organization/private-write behavior and
  authenticated browser recovery remain Batch E verification debt.

## Batch E final acceptance update — 2026-10-31

- Complete isolated regression is green: 711 backend tests passed, 43 explicit
  environment/live skips, 177 frontend tests passed, and build/lint/compilation,
  migration and single-head checks passed.
- D14-R01–R09 and D14-R11–R13 have executed deterministic/persisted evidence;
  no P0/P1 account-isolation, approval-binding or leakage regression was found.
- D14-R10 remains a product/privacy decision. A non-destructive proposal now
  recommends immediate mutation blocking on revocation, minimal audit metadata,
  and a separately approved bounded deletion workflow for raw private artifacts.
- Live private OAuth, organization policy, reconnect/rate-limit behavior and
  live content reads remain BLOCKED because no exact disposable repository,
  account or live-read authorization was supplied.
- Fixture-backed browser evidence confirms private discovery, issue navigation
  and pre-provider disclosure, but exact viewport/account-switch/publication
  interaction evidence remains pending.

Final Day 14 risk verdict: **PARTIAL ACCEPTANCE**. Deterministic security gates
pass; live and complete responsive-browser evidence must not be inferred.
