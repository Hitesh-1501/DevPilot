# DevPilot Final Stabilization Plan

## Working branch

All stabilization work remains on `codex/final-stabilization-release`, originally
based on reviewed `develop` commit `988ce44`. Batch C began from revision
`50eaca3`, after the reviewed Batch B offline-gate repair. No stabilization batch
performed a push, merge, release, or deployment.

Batch D1 audited revision `2bf1d5c` on the same branch. It made no application,
schema, migration or dependency change because no workflow contract defect was
reproduced.

## Batch A completed scope

1. Shared account-scoped repository suggestions in the header and repository list.
2. Two-character repository filtering consistency in onboarding.
3. Dark, restrained search/focus/dropdown presentation.
4. Knowledge Base lifecycle verification without weakening private policy.
5. Reports/Report Details persistence and artifact-flow audit.
6. Terminal report metric correction for saved validation failures.
7. Focused, full frontend, persisted backend, build, lint, and compile checks.

## Required local browser acceptance

The in-chat browser cannot connect to the host Vite server, so the following is
the only outstanding Batch A acceptance work:

1. Start the existing backend with deterministic local data and the frontend
   without invoking GitHub sync, publication, or an AI provider.
2. Sign in with the approved local test account.
3. At 1440, 1024, 768, and 390 px verify:
   - global and repository-page suggestions appear at two characters;
   - Arrow Up/Down, Enter, Escape, click, visible focus, and long names;
   - an account change cannot retain the previous suggestions;
   - visibility/language/report dropdowns remain dark and keyboard operable;
   - Knowledge Base data, empty, error, timeout, and Retry states;
   - Reports filters, history navigation, details, absent/stale artifact states;
   - no unintended horizontal page overflow.
4. Record real screenshots and network evidence. Do not count source inspection
   or production build output as browser evidence.

## Batch B completed scope

1. Protected application offline/reconnecting/backend-unavailable/access-denied gate.
2. Ordered session revalidation before reconnect read refresh.
3. Non-replaying mutation defaults and bounded safe-query retry behavior.
4. OAuth callback recovery without incorrect onboarding fallback.
5. Login offline prevention and existing session-expiry preservation.
6. Knowledge Base/repository read refresh after secure recovery.
7. Abort/stale response handling for repository request lifecycles.
8. Deterministic auth/provider/publication safety regression coverage.
9. Active dual-endpoint internet reachability checks for browsers that keep
   `navigator.onLine` true after external connectivity is lost.
10. Browser-verified protected offline startup, mid-session blocking and
    session-validated recovery using a removed deterministic fixture.

### Pending Batch B browser acceptance

The in-chat browser still cannot connect to the host Vite server. In an approved
authenticated local browser, verify:

1. physical Wi-Fi loss as an additional confirmation of the deterministic
   rendered-browser offline acceptance;
2. backend stopped while browser connectivity remains online;
3. request timeout, 401 expiry, 403 denial and 429 provider limit messages;
4. logout/account switching with no prior-account content flash;
5. Knowledge Base and two-character repository suggestions after recovery;
6. publication uncertainty still offers reconciliation and never auto-publishes;
7. keyboard focus, mobile layout and reduced motion for the connectivity state.

Record real network evidence and screenshots. Do not treat source tests as a
substitute for this browser acceptance.

## Batch C completed scope

1. Repository-wide source, test, migration, asset, script, and documentation
   inventory with conservative active/legacy/unused/uncertain classifications.
2. Removal of four unreachable starter/retired assets, six empty unused feature
   barrels, one obsolete execution marker, one empty root npm lockfile, and one
   ineffective nonstandard pytest configuration file.
3. Descriptive renaming of repository/issue, analysis/plan, and workflow
   stylesheets with production, test, and QA fixture imports updated.
4. Archival of the obsolete bootstrap completion claim with an explicit
   historical warning rather than deletion.
5. Consolidated documentation index plus corrected developer and API guides.
6. Full frontend, focused deterministic AI, focused persisted backend/API,
   compilation, OpenAPI construction, Alembic-head, and diff checks.

No application behavior, API contract, schema, dependency, approval gate, or
security boundary changed in Batch C. Ambiguous legacy modules, root test
scaffolding, smoke scripts, migrations, screenshots, and audit records were
retained.

## Batch D1 completed scope

1. Traced the hybrid LangGraph/service workflow from issue analysis through
   reports and public Knowledge Base ingestion.
2. Verified stage ownership, persisted schemas, lifecycle transitions, retries,
   cancellation, durable attempts and evidence provenance.
3. Revalidated separate plan/publication approvals, immutable digests, pinned
   source identity, proposal integrity and explicit publication confirmation.
4. Ran the full safe frontend suite, deterministic AI suite, broad persisted
   backend/API suite, build, lint, compilation, OpenAPI and migration-head checks.
5. Recorded agent and security acceptance without converting mocks into live
   provider, GitHub, Docker or browser evidence.

Batch D1 is **PASS for deterministic/persisted scope** and **PARTIAL overall**.
No application defect was reproduced, so the audit did not introduce a speculative
code change.

## Remaining stabilization work

- Batch A and B authenticated multi-viewport/browser scenarios listed above
  remain separate acceptance work where not already covered by rendered fixtures.
- Batch D1 live Gemini, live GitHub publication/reconciliation and authenticated
  workflow browser acceptance remain NOT RUN under its safety restrictions.
- Day 13 heavy Java/Kotlin and other real Docker runner verification remains
  deferred under the existing 8 GB development-machine decision.
- Private Knowledge Base ingestion/reuse remains disabled until a retention and
  deletion policy is explicitly approved.
- At the end of Batch C the root README remained intentionally minimal; Batch E2
  subsequently replaced it with the implementation-backed GitHub homepage recorded
  below.
- D2 was subsequently authorized and is recorded below. Do not begin D3,
  Batch E, release preparation, or additional cleanup without explicit user
  authorization.

## Batch D2 completed scope

1. Audited database models, migrations, repositories, services and API contracts
   for analyses, plans, decisions, runs, attempts, events, publications, reports
   and knowledge records.
2. Revalidated account isolation, source binding, durable workflow claims,
   cancellation, lease recovery, idempotent events and report/knowledge evidence
   digests against isolated PostgreSQL/Redis tests.
3. Revalidated encrypted GitHub credentials, OAuth replay protection, bounded
   discovery, safe error mapping, source freshness, publication single-writer
   behavior and explicit reconciliation through mocked GitHub contracts.
4. Fixed D2-001: an explicit GitHub `null` now clears saved nullable repository
   metadata instead of leaving a stale description or language.
5. Ran the full safe backend and frontend suites, focused D2/migration tests,
   build, lint, compilation, Alembic-head and diff checks.

Batch D2 is **PASS for deterministic/persisted/mocked-GitHub scope** and
**PARTIAL overall** because live GitHub acceptance is intentionally not run.

### Remaining work after D2

- Live OAuth/private discovery, organization-policy and remote publication/
  reconciliation checks require a designated disposable GitHub account/repository
  and separate authorization.
- Authenticated browser recovery/account-switch acceptance remains pending.
- Private Knowledge Base ingestion/reuse remains disabled until policy approval.
- Do not begin D3 or Batch E without explicit user authorization.

## Batch D3 completed scope

1. Audited authentication, OAuth encryption/state, account isolation, source and
   patch boundaries, approvals, publication reconciliation, knowledge policy,
   CORS, error handling and tracked-secret hygiene.
2. Added fail-closed production configuration validation and removed the runtime
   requirement for a test-only GitHub credential.
3. Updated the environment example with the existing OAuth scopes, AES-GCM key
   ring, active key and plaintext-migration controls.
4. Replaced eager page imports with lazy route chunks and measured the initial
   JavaScript reduction from 807.64 kB to 353.80 kB (56.2%).
5. Revalidated query bounds, repository-search cancellation, workflow polling,
   ORM loading and indexes without speculative cache/schema changes.
6. Ran the full safe backend/frontend regressions, build, lint, compilation,
   OpenAPI/Alembic checks and locally available dependency checks.

Batch D3 is **PASS for deterministic security, persisted integration,
configuration and measured frontend performance scope** and **PARTIAL overall**.

### Remaining work after D3

- Live GitHub/Gemini and authenticated multi-viewport browser acceptance remain
  NOT RUN under Batch D3 restrictions.
- Heavy Day 13 Docker runner acceptance remains deferred for the 8 GB machine.
- Private Knowledge Base ingestion/reuse remains disabled pending policy approval.
- `pip-audit` is unavailable and the checked-in backend virtual environment has
  no functional pip module; perform a Python advisory scan in a rebuilt isolated
  environment before production release.
- `/api/v1/health` remains a liveness endpoint, not PostgreSQL/Redis readiness.
- Batch E may begin only with explicit authorization and must carry these PARTIAL
  limitations forward; no release claim may convert them into PASS.

## Batch E1 completed scope

1. Inventoried every implemented UI route and reviewed the active page, shell,
   state, responsive, focus and reduced-motion contracts.
2. Ran the complete 198-test frontend contract suite, production build and
   ESLint successfully.
3. Attempted rendered acceptance through the in-chat browser against loopback
   and LAN Vite endpoints, including the safe workflow production-component
   fixture.
4. Recorded the browser transport failure as BLOCKED rather than claiming visual
   acceptance from source tests or build output.
5. Made no speculative component/CSS change because no rendered product defect
   was reproduced.

Batch E1 is **PASS for automated frontend regression scope** and **PARTIAL
overall**. Authenticated browser acceptance at 1440, 1024, 768 and 390 px remains
BLOCKED by the in-chat browser's inability to reach the host server. The checked-
in backend virtual environment also cannot run the requested safe AI pytest
command and requires an isolated rebuild before new backend verification.

### Remaining work after E1

- Execute `FINAL_BATCH_E1_BROWSER_ACCEPTANCE_MATRIX.md` in a reachable,
  authenticated browser using deterministic fixtures and save real screenshots.
- Fix only defects reproduced during that rendered pass and add focused
  regression coverage.
- Preserve all D1–D3 live-provider, GitHub, Docker and private Knowledge Base
  policy limitations.
- Do not begin E2, rewrite the root README, release, commit, push, merge or deploy
  without explicit authorization.

## Batch E2 completed scope

1. Replaced the placeholder root README with an implementation-backed GitHub
   homepage covering purpose, workflow, architecture, stack, structure, setup,
   OAuth safety, migrations, testing, limitations and college-project context.
2. Added a safe demonstration guide that distinguishes persisted fixtures from
   live GitHub/Gemini behavior and stops before remote publication.
3. Added one release-readiness checklist that carries every browser, provider,
   Docker, private-policy, dependency-scan and health/readiness limitation
   forward without converting it into a pass.
4. Inventoried screenshots and diagrams. Historical screenshots were not used as
   current release evidence; a current multi-viewport capture checklist remains.
5. Corrected the root environment example so Docker Compose's PostgreSQL values
   are documented without adding credentials.

Batch E2 is **PASS for documentation preparation** and the overall project
remains **PARTIAL for release acceptance**. DevPilot is suitable for a controlled
fixture-backed college demonstration, but it is not claimed production-ready.

### Stop after E2

- Do not commit, push, merge, deploy, create a release, or enable private
  Knowledge Base retention automatically.
- Resolve and execute the remaining gates in
  `FINAL_RELEASE_READINESS_CHECKLIST.md` before any production-readiness claim.

## Critical UI regression hotfix

1. Moved shared premium metric-card styles out of the lazy application route
   chunk so a cold Dashboard render has the same bounded layout as a return visit.
2. Replaced per-route protected shells with one nested protected application
   shell and route outlet, preventing routine navigation from remounting global
   session/connectivity validation.
3. Kept lazy-route loading inside the stable sidebar/header shell.
4. Replaced Knowledge Base's dependency on the AI Analysis button class with
   route-owned accessible empty/error/timeout action styling.
5. Added focused route/CSS regression coverage and passed the complete 201-test
   frontend suite, build and lint.

The hotfix is **PASS for automated frontend scope** and **PARTIAL overall**.
Rendered multi-viewport acceptance remains BLOCKED because the in-chat browser
could not reach the running host Vite server (`ERR_CONNECTION_TIMED_OUT`). No
screenshots or browser PASS were claimed.

### Stop after the UI hotfix

- Do not commit, push, merge, deploy or create a release automatically.
- Complete the blocked rows in
  `FINAL_UI_REGRESSION_HOTFIX_ACCEPTANCE_MATRIX.md` from a browser that can reach
  the authenticated local application before final visual acceptance.
