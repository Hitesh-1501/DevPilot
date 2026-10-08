# Ten-day execution plan

Prepared 8 October 2026. Days are workday slots, not a calendar commitment.
Day 1 is the completed audit; Day 2 starts after user approval. All later tasks
below are proposals, not implemented behavior or newly registered routes.

## Capacity and scope

Assume one primary engineer using AI assistance, approximately 6 focused hours
per implementation day, with 20-25% retained for integration and unexpected
failures. Nine remaining days provide about 40-43 planned engineering hours.
These are estimates, not delivery guarantees. The full named requirements need
materially more time: later execution isolation, PR writes, knowledge retrieval,
and multi-user storage cannot all be safely added in one Day 6/7 block.

Recommended release commitment: reliable authentication/configuration; normal
repository navigation; issues -> analysis -> complete reviewable plan -> human
approval -> bounded repository understanding -> ordered task -> validated coding
preview -> truthful branch status -> persisted diff/history. Shared theme,
responsive layouts, relevant states, security gates, and tests are part of every
slice. A successful preview is not a successful test run, pushed commit, or PR.

Conditional extensions retain their priority in the final requirements, but
require an explicit release-scope decision: controlled Testing Agent; structured
Review Agent; Documentation Agent; approved commit/PR creation; structured
knowledge storage/retrieval. Deferring one is a recorded scope reduction, not
completion of that requirement. Reports/history based on existing workflow data
are cheaper than inventing a reporting agent and should land first.

If all final requirements are mandatory in ten days, add engineering capacity or
extend the sprint. Do not silently trade away patch safety, approval, or testing.

## Critical path and recommended task order

1. Establish repeatable verification and isolated test infrastructure.
2. Fix OAuth/session/configuration boundaries; clear account-specific caches.
3. Deliver repository list/details navigation using existing APIs and state tools.
4. Complete missing plan data and evidence labeling without bypassing approval.
5. Reconcile `feature/coding` into an isolated integration branch while preserving
   develop's environment cleanup; repair coding safety before exposure.
6. Verify the persisted service/API coding path, not just standalone graph tests.
7. Add duplicate-execution control, visible progress, cancellation/recovery, and
   reliable historical retrieval.
8. Complete reviewable diffs, branch truthfulness, evidence-based reports.
9. Only then extend to tests/review/docs/PR/knowledge if gates and capacity allow.
10. Regress the integrated journey, freeze features, and prepare a reproducible demo.

Dependencies: auth/access -> repo identity and configured ref -> synced issue ->
validated analysis -> approved plan -> workflow/context -> eligible task -> coding
and deterministic validation -> reviewable persisted changes. PR creation further
depends on controlled materialization/commit of validated changes, explicit
developer approval, write permissions, stale-base handling, and idempotency.
Creating an empty branch alone is insufficient to create a useful PR.

## Daily slices

| Day | Backend / AI / database | Frontend and integration | Verification and exit gate | Budget |
|---|---|---|---|---|
| 1 | Audit actual checkout and unmerged Week 5; inspect models/migrations, GitHub, Redis and dependencies. | Inventory actual routes, flow diagrams, theme and target screens. | Deliver audit/matrix/plan/rules and honest test/build baseline. No implementation. | Completed audit |
| 2 | Make OAuth state/handoff atomic and browser-bound; enforce config validation on save with capability-dependent permissions. Establish isolated DB/Redis test targets and opt-in live tests. | Fix lint setup; bounded request/error handling for entry flow; clear cached account data; use existing shared tokens/states. | Auth replay/mismatch/expiry; config bypass/foreign repo/nonexistent branch/read-only permission tests; refresh/logout/cache checks; build and lint. | 5-6 h; spill noncritical entry polish to D3 |
| 3 | Reuse repository list/search/branches/config APIs. Add only missing detail contract through existing layers. Diagnose multi-account uniqueness; migrate only if required for approved scope. | Replace `/repositories` placeholder; implement reviewed detail/tab route proposal; link Dashboard -> Repositories -> Details -> Issues/Branches/Settings; reuse issue detail/comments. Replace fabricated dashboard data with real data or honest empty states. | New/returning user navigation, repo ownership, pagination/search/no results, long names, 403/rate-limit errors; relevant API tests and browser smoke. | 5-6 h |
| 4 | Extend plan schema/persistence/API minimally for business impact, risk, rollback, evidence-backed required files; keep historical rows readable. Preserve dependency validation and approval. | Show confidence, uncertainty, mock/heuristic provenance, guided effort estimate; clear approval/rejection and retry states. | Invalid AI output, unknown file/task/cycle, missing analysis, stale approval; migration test for old plans; analysis -> approval slice. | 5-6 h |
| 5 | Review and integrate existing Week 5 source, preserving cleanup. Repair R5-R8: task context, eligibility/locking, fail-closed scope/path validation, trusted originals/diffs, branch status, client cleanup. | Integrate existing CodeChangeViewer and execution actions; explicit validation errors, disabled dependency-blocked tasks, remote-branch warning. | Service/API tests prove real context reaches prompt; hostile paths/patches rejected; unauthorized/dependency-blocked/duplicate execution denied. Core reaches a persisted diff. | 6 h; high uncertainty; extension scope closes if missed |
| 6 | Harden workflow progress/transaction boundaries, duplicate start, cancellation/recovery, configured ref, and sequential patch baseline. No new worker framework unless justified. | Stable polling, history selection, retry and cancellation semantics; readable task/branch/diff states. | Concurrent start/cancel/execute, restart recovery, refresh history, no false completed state. Full core happy path and major failures pass. | 5-6 h |
| 7 | Build minimal report projection from persisted runs/events and changed-file impact. If core already green, choose ONE conditional extension below. | Report/history using existing shell; measured timestamps/counts; unavailable metrics explicitly marked. | Account isolation, historical pagination/filtering, correct numerator/denominator, zero-run state; no invented coverage/AI metrics. | 4-5 h; extension uses only released reserve |
| 8 | Fix remaining API/state defects found during UX review. Complete an already-started extension only if it can pass its gates. | Cross-screen consistency/accessibility/responsive review; existing states started D2-D7 now polished. Notifications/settings/profile show supported behavior only. Reduced motion and large diff/long text handling. | Browser pass at 1440, 1024 and 768 px; keyboard/focus; offline/timeout/session expiry; build/lint. | 4-5 h |
| 9 | Integrated API/database regressions in isolated services; security/negative tests; external smoke with a known demo repo if access is available. | Full journey, refresh/back navigation, duplicate clicks, permission errors, retries; no hidden manual state repair. | Core and approved extensions pass happy/failure paths. Record blockers; feature freeze. Never bypass a failing safety gate. | 5-6 h |
| 10 | Verify clean installation/startup, migration upgrade on disposable DB, Redis configuration, environment examples and release notes. | Final restrained polish, demo script, accurate screenshots and visible scope. | Backend tests, build/lint, reviewed diff, clean intended Git state, known issues; reproducible demo. Merge/release only under separate authorization. | 4-5 h |

Days 2-6 have tight budgets. The feature matrix gives feature-level estimates
including overlapping work; do not add those estimates blindly. If a daily gate
fails, move work into reserved extension/polish capacity and update the scope
explicitly. Day 9 and safety validation should not become feature-development days.

## Conditional extension work packages

| Package | Smallest acceptable slice | Incremental effort | Gate / scheduling |
|---|---|---|---|
| Testing Agent, summary, coverage, regression | Structured test plan plus orchestration of approved commands in a disposable isolated environment; store execution provenance, logs, exit codes and real coverage where available. A recommendation alone is not executed testing. | 12-20 h | Starts after D6 core gate; cannot fit one D7 slot. Needs additional capacity or extension. No host execution of arbitrary generated commands. |
| Review Agent | Provider-agnostic structured security/performance/maintainability findings tied to patch/file evidence; AI assessment labeled, validator remains authoritative. | 6-10 h | After validated patch and stable result persistence; parallelizable once contracts frozen. |
| Documentation Agent | PR title/body/changelog derived from verified changes and actual test evidence; explicit 'not run' where appropriate. | 4-6 h | Candidate D7 extension if core green; expose preview only. |
| Approved GitHub PR creation | Separate review approval; materialize validated changes on isolated branch; check base SHA/write permission; idempotent commit/PR creation; persist URL/status; never auto-merge. | 12-20 h | After testing/review/docs gates; dedicated demo repo only. Not bundled into doc preview. |
| Knowledge lifecycle | PostgreSQL records tied to user/repo/issue/run/SHA; approved issue/solution/lesson entries; bounded repo-scoped retrieval as supplemental context; current code evidence wins. | 8-12 h | Optional D7-D8 with extra capacity; no vector DB required. Must test cross-project leakage and stale knowledge. |
| Notification/profile/settings expansion | Only meaningful persisted events/preferences/profile fields with supported API contracts. | 4-8 h | After core; avoid adding all illustrated screens to fill navigation. |

Priority here follows the final requirements' importance, while feasibility is
separate. For example knowledge retrieval is critical in the full vision but
does not precede patch safety in the core delivery dependency chain.

## Safe parallel-work opportunities

These are proposed work divisions; no agents or extra chats were spawned.

- Entry security owner: auth router/services and focused backend tests. UI-state
  owner: existing Axios clients/state components/theme, coordinated on one error
  contract. Freeze auth response changes before concurrent frontend integration.
- Repository navigation owner: repositories pages and route integration. Planning
  owner: AI schemas/prompts/plan persistence. Shared ownership/ID/API conventions
  must be agreed first; only one person edits global routing at a time.
- Coding validator owner: pure contracts, diff generation, validation and hostile
  input tests. Workflow owner: service, repository, state transitions and execution
  API. Viewer owner can work against fixtures after the code-change contract is
  frozen; integrations go through one workflow owner.
- After contracts stabilize, documentation/review agents can be separate slices;
  neither should edit orchestration while the workflow owner is changing it.
- One migration owner serializes revisions and checks a single Alembic head.
  One integrator owns `App.tsx`, workflow state/contracts, shared client changes,
  lockfiles and final cross-slice testing. Use separate branches/worktrees for
  simultaneous edits, not concurrent writes to the same checkout.

Do not parallelize schema changes against UI consumers before contracts settle,
branch/commit publication against unstable validation, or knowledge ingestion
against results whose success semantics are not defined.

## Specific Day 2 proposal for approval

**Goal:** make entry/configuration trustworthy and establish repeatable checks.
Do not integrate Week 5 or redesign the whole application in this slice.

1. Repair lint configuration and the malformed `shared/__init__.py`. Remove only
   the tracked virtual-environment config from Git tracking while preserving the
   local environment. Keep dependency changes to the minimum required for lint.
2. Split/default-isolate tests: explicit `_test` DB verification, dedicated Redis
   test namespace/database, live GitHub tests opt-in; retain existing tests. Fix
   documented start/test commands and import-path configuration if reproducing
   clean startup confirms the issue.
3. Add atomic OAuth state/handoff issuance/consumption, initiating-browser binding,
   and safe failure redirects. Reuse Redis and existing services/contracts.
4. Make configuration save call authoritative validation; verify branch directly
   (not only first page); require write access only for an enabled supported
   write feature; preserve repo ownership and path/body ID checks.
5. Clear workflow cache on identity change/logout; prevent an in-flight refresh
   from restoring a logged-out session. Bound entry requests and distinguish
   transient refresh/network failure from invalid credentials. Preserve user input.
6. Apply shared loading/error/retry/permission/session-expired treatment to the
   touched login/callback/configuration screens using current tokens/components.

Likely files: `frontend/eslint.config.js`, `frontend/package.json`/lock only if
needed; `shared/__init__.py`; backend test configuration; `auth.py`,
`oauth_state_service.py`, `oauth_handoff_service.py`, configuration service/router;
`authenticatedClient.ts`, `authStore.ts`, `signOut.ts`, query provider; affected
auth/onboarding pages and focused tests. Scope the final file list after the
initial reproduction; do not perform unrelated cleanup.

Acceptance gates:

- Exactly one of two concurrent consumers receives a valid OAuth handoff; reused,
  expired, wrong-browser, and missing states fail safely; no secret appears in URL
  or logs. A valid OAuth round-trip retains the intended next step.
- Direct invalid save cannot bypass validation. Foreign repo rejected, nonexistent
  branch rejected, read-only supported setup works without PR permission; save
  failures preserve inputs and do not mark onboarding complete.
- One bounded refresh for simultaneous 401s; invalid session redirects once;
  temporary network loss has recoverable UX; logout wins over late refresh.
- User B cannot see user A's workflow cache after account switch.
- Isolated relevant backend tests, 115 baseline tests, frontend type/build and
  lint pass. Record live OAuth smoke separately if credentials permit it.
- Review diff; no secrets/venv/build artifacts included; update audit statuses
  only for behavior actually verified.

Estimated effort: 6-10 hours because the auth concurrency and test isolation
work is substantive. If limited to six hours, complete checks and security
boundaries first; move entry-screen polish into Day 3. Stop at a reviewed,
tested change set; approval of Day 2 does not imply publishing or merging.
