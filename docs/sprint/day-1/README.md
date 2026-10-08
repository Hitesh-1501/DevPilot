# DevPilot Day 1 audit

Audit date: 8 October 2026 (Asia/Calcutta). Application: `D:/web projects/DevPilot`.
References: `C:/Users/Asus/Documents/DevPilotAI_resouces`.

## Decision summary

The active application is a Week 4 baseline with substantive authentication,
repository onboarding, issues, analysis, planning, and read-only orchestration.
Its workflow ends at `ready_for_execution`. Week 5 exists on **unmerged
`feature/coding`**, and requires safety and integration repairs before adoption.
The reference documents overstate the active checkout's capabilities. Do not
rebuild Week 5 from scratch or merge it without review.

The frontend production build passes and 115 isolated tests pass. Lint is broken.
The full database/API suite and live end-to-end journey are **not verified**.
Normal repository navigation, genuine dashboard data, and several final plan
fields are still missing. Later agents, PR publishing, and knowledge storage are
not implemented. The full vision is not a credible unconditional nine-day
implementation commitment for one engineer; the plan defines a core delivery and
explicit extension gates.

No application source, dependencies, database contents, or reference originals
were changed during this audit. Only documentation/rules were authored. The
production build generated ignored `frontend/dist` output. No merge, commit,
push, GitHub mutation, migration, or live LLM request was performed.

## Deliverables

- [Feature matrix](FEATURE_MATRIX.md): every named final requirement, source/API/
  test evidence, gaps, risk, priority, effort, target day, and acceptance criteria.
- [Routes and API contracts](ROUTES.md): actual routes, missing screens, and
  separation of initial setup from normal repository navigation.
- [Ten-day plan and Day 2 proposal](SPRINT_PLAN.md): critical path, vertical slices,
  ownership boundaries for safe parallel work, scope gates, and task order.
- [Repository rules](../../../AGENTS.md): architecture, safety, UI, and verification.
- [Inventory](INVENTORY.md): recursively enumerated source/reference artifacts,
  migrations, tests, and visual-reference review scope.

## Git baseline and Week 5 reconciliation

| Item | Verified finding |
|---|---|
| Starting branch | `develop` |
| Starting working tree | Clean (`git status --short` empty) |
| Baseline commit | `8c14181` - remove tracked virtual environments/cache files |
| Audit branch | `codex/day-1-audit`, created from the unchanged baseline |
| Week 5 candidate | Local `feature/coding` at `9cfbf6f88d8d87f6971926d9cb94653e11e6c6c7` |
| Divergence | `git rev-list --left-right --count develop...feature/coding`: 1 / 8 |
| Candidate changes | 30 files, 2,198 insertions, 72 deletions relative to merge base |
| Remote freshness | Local remote-tracking refs inspected; no fetch, so remote state is not verified |

The eight coding commits contain `ai/agents/coding_agent`, coding prompts,
`BranchManager`, workflow task execution, a diff viewer, and five coding test
files. They do not contain a complete Testing/Review/Documentation/PR pipeline.
The coding branch still tracks old virtual-environment artifacts. Integration
must preserve develop's cleanup; switching the shared checkout to that old
branch or copying its entire tree is inappropriate.

One environment artifact remains tracked in the audited baseline:
`.venv/pyvenv.cfg`. No `.env` file is tracked in the current index; example files
are tracked. This is not an exhaustive historical secret scan or proof that all
credentials are safe. Local `.env` values were not printed or copied into reports.

## Architecture and dependencies

The intended architecture is substantially present. Keep it.

| Layer | Actual implementation and limitations |
|---|---|
| Frontend | React 19, TypeScript, Vite 5; feature folders; React Router in `frontend/src/app/App.tsx`; shared `AppLayout`, header/sidebar. Zustand handles auth/profile/onboarding/theme. TanStack Query handles workflow server state; older pages fetch through effects/Axios. |
| Backend | FastAPI routers in `backend/app/api/v1`; services and repositories; SQLAlchemy async sessions; PostgreSQL UUID/JSONB models; Alembic. Some routers directly call repositories or coordinate GitHub operations. Do not expand these exceptions while adding features. |
| Authentication | JWT access tokens; database refresh sessions; GitHub OAuth; Redis state and handoff; profile and onboarding-completed response. Frontend protects routes using persisted auth state; API independently checks tokens and users. |
| AI | Pydantic contracts and semantic validation; `LLMClient`; Gemini implementation plus deterministic mock. LangGraph approval gate -> context -> repository analysis -> task breakdown -> coordinator. No active coding node. |
| Repository evidence | Tree/file reader, ranking, import parsing, smart excerpts, path verification, task mapping. Limits: 5,000 / 300 / 12 paths/files, 40 KiB/file, 6,000 characters/file, 40,000 total. |
| GitHub | Existing `GitHubClient`, typed error classes, pagination/rate-limit metadata; repository and issue sync. Current branch fetcher module is a stub; read-only branch listing is implemented in `RepositoryFetcher`. |
| Persistence | Ten application tables plus Alembic version; nine migration files, one head. Workflow tasks/context are JSONB; events are separate rows. No code-change/report/knowledge/PR-specific persisted model in the active checkout. |
| Redis / jobs | Redis is used for OAuth state/handoff. Celery and RQ are declared dependencies, but no configured execution worker is present. Do not claim durable background orchestration. |
| Other scaffolding | `ai/documentation/main.py`, `ai/reporting/main.py`, scoping/webhook modules and much of root `tests/` are stubs. Installed dependencies do not prove implemented features. |

Dependency findings are from manifests and installed metadata, not a vulnerability
audit. `pip check` reports no broken installed requirements. Python requirements
are pinned; frontend uses ranges plus a lockfile. React 19 is paired with React 18
type packages. ESLint 8 dependencies conflict with the newer flat-config APIs in
`eslint.config.js`, and `typescript-eslint` is not declared/installed. Fix the
lint configuration with the smallest justified dependency/configuration change.
No dependency upgrades were made.

Configuration is duplicated in `backend/app/core/config.py` and
`backend/app/config/settings.py`; the active application imports the former.
`github/utils/client.py` imports it as `backend.app.core.config` while most backend
modules use `app.core.config`, allowing duplicate module instances. Startup's
`PROJECT_ROOT` in `backend/app/main.py` resolves to `backend`, not the repo root;
verification used explicit PYTHONPATH. Clean-environment startup needs testing.
The factory default model (`gemini-2.0-flash` via settings) differs from the client
default (`gemini-3.6-flash`); availability of either configured name was not
verified against the provider. Document and test one explicit configured model.

## Documentation versus implementation

1. Current status/final requirements say Week 5 is complete. It is missing from
   develop and only partial, unverified work on `feature/coding`.
2. Repository discovery/search/branches exist during onboarding, but the normal
   `/repositories` page is a placeholder and no repository-detail route exists.
3. Business impact, plan-level risk, rollback, and verified required-file fields
   are absent from `EngineeringPlanResult`. Effort is a client-side mapping of
   qualitative task complexity, not a model-returned estimate.
4. Analysis stores confidence but `AIAnalysisPage` does not render it. Its
   `affected_areas` are model text, not verified affected-file paths.
5. Dashboard counts, repositories, and recent data are hard-coded; empty cards
   render alongside populated cards. They cannot support reports or success rates.
6. Reports/notifications/settings routes show headings only; profile retrieval
   exists but no profile editor route or save API exists.
7. Flow diagrams illustrate reports/details, build/test validation, and later
   screens. Actual code does not implement those capabilities. Target images are
   visual references, not completion evidence.
8. Internal docs mention GPT-4, embeddings, infrastructure/deployment guides,
   Prettier/pre-commit, and frontend tests that are not supported by this checkout.
   `Makefile` calls an absent frontend `test` script. Root `pytest.toml` is not a
   standard configuration filename for the installed pytest 8.3.4.

## Security and integration risk register

These are source-based findings unless explicitly marked executed. No exploits
were run against accounts or external services. P0 blocks the affected capability;
P1 must be addressed within its delivery slice.

| ID | Priority / risk | Evidence and consequence | Required resolution |
|---|---|---|---|
| R1 | P0 / high | `oauth_state_service.py` uses EXISTS then DELETE; `oauth_handoff_service.py` uses HGETALL then DELETE. Concurrent calls can consume the same item. HSET/EXPIRE is also split. | Atomic consume and expiry, replay/concurrency tests. |
| R2 | P0 / high | `auth.py` creates server-side state without binding it to the initiating browser. Callback accepts any valid state. | Bind callback to initiating session/browser, reject mismatch/expiry; verify OAuth denial reaches a usable frontend error state. |
| R3 | P0 / high | `github.py` save endpoint calls configuration persistence without validation. Separate validation requires draft-PR write permission even when disabled, and checks only first 100 branches. | Validate on save, capability-dependent permissions, exact branch verification, negative API tests. |
| R4 | P0 / high | `workflow_service.py` awaits the whole graph before API commit. Running events are invisible to other requests until completion; no durable worker, cooperative cancellation, or open-run uniqueness constraint. | Persist progress boundaries; enforce atomic duplicate-start protection; define cancellation and interrupted-run recovery. Reuse existing architecture. |
| R5 | P0 / high | Coding branch `execute_task` reconstructs state without stored plan/analysis/repository understanding. `_task_slice` emits files only when understanding exists. Fetched content consequently never reaches the prompt. | Restore validated persisted context, pin repository SHA, prove expected file content reaches CodingAgent using a service-level test. |
| R6 | P0 / high | Coding branch accepts any existing task in an open run, without checking dependency completion, task readiness, duplicate execution, or agent type. | Enforce eligibility in service/API and an atomic execution claim, independent of UI. Test out-of-order and concurrent requests. |
| R7 | P0 / high | Coding validator's protected patterns anchor at repo root; CREATE outside allowed files only warns; patch-only content is accepted without parsing/reconstruction. Model task IDs/original contents/patches are not consistently checked against trusted inputs. | Fail closed on scope/sensitive paths at every depth; reject mismatched task IDs; derive diffs from trusted originals; validate patch/content/action consistency, duplicates, traversal, and syntax. |
| R8 | P0 / high | Coding branch records `remote_warning`, but service persists only branch name and advertises successful isolation. Branch checks cover fixed names/default, not arbitrary protected existing branches. Client is not closed on execute-task paths. | Persist verified branch state/SHA/permissions; expose failed remote creation truthfully; enforce actual protection; close clients in finally. |
| R9 | P1 / high | Auth store persists access/refresh tokens to localStorage; DB stores GitHub/refresh tokens as plain Text with no encryption/hashing shown. | Assess encrypted GitHub token storage and hashed refresh tokens; document threat boundary/migration. Protect browser session against XSS; storage redesign needs a concrete reviewed contract. |
| R10 | P0 / high | Workflow query keys are not user-scoped; `signOut.ts` clears Zustand stores but not TanStack Query cache. | Clear account caches on logout/session failure or key by user; test account A -> B navigation and in-flight refresh/logout races. |
| R11 | P1 / high | Axios clients have no explicit timeout; latest-plan hook converts every error to null; refresh failure clears auth even for transient network errors. | Bounded timeout/retry, distinguish absence from network/forbidden, preserve recoverable session/form state. |
| R12 | P1 / medium | Workflow uses repository default branch, ignoring saved configured branch. AI flags are persisted without execution consumers; automatic-analysis toggle has no worker/webhook implementation. | Honor supported configuration at execution boundaries; label/remove unsupported promises pending scope. |
| R13 | P1 / high | `Repository.github_id` is globally unique while access belongs to one account; sync looks up globally and updates without adding the second account's relationship. | Test two users accessing the same repo; decide minimal account-scoped uniqueness/association migration before multi-user demo. |
| R14 | P1 / medium | GitHub client prints raw response bodies; provider/workflow exception strings can be persisted and shown. DEBUG defaults true. | Redact/bound logs and public errors; production configuration checks; retain useful safe diagnostics. |
| R15 | P1 / medium | Backend conftest creates a test DB/schema at import, Redis is not redirected, some GitHub tests use real tokens; root repository tests bypass backend safety fixture. | Separate deterministic/integration/live tests; assert explicit test DB and isolated Redis; no live calls in default suite. |
| R16 | P1 / medium | AST scan found invalid syntax in `shared/__init__.py`; `.venv/pyvenv.cfg` remains tracked. | Small targeted corrections after approval; do not run broad environment cleanup. |
| R17 | P1 / high | Missing final fields, placeholder routes, no frontend behavioral/E2E suite, and narrow branch tests make screenshot-based completion claims unreliable. | Deliver vertical slices with real data, meaningful failure checks and explicit verification records. |

Additional limits: list-workflow results are capped at 50, then repository-filtered
in the router, so older repository runs may disappear. Issue all-repository view
fans out calls and applies priority filtering client-side; pagination/filter
semantics require tests with larger datasets. Approved-plan decisions use a
read/check/update sequence and need a concurrent approve/reject test.

## Test and build baseline

Commands below run from repo root unless a working directory is specified.
PYTHONPATH was `D:/web projects/DevPilot;D:/web projects/DevPilot/backend`.

| Check | Result / practical limit |
|---|---|
| `git status --short`, branch/log/ref inspection | Initial tree clean. No remote fetch. |
| `npm.cmd run build` in frontend | PASS: TypeScript build + Vite 5.4.21, 2,028 modules, 9.30 s bundling. Initial sandbox run failed EPERM resolving main.tsx; approved rerun passed. JS ~436 kB / 131 kB gzip; two images exceed 1 MB each. |
| `npm.cmd run lint` in frontend | FAIL before linting: missing `typescript-eslint`; config also references newer ESLint APIs. No lint-clean claim. |
| `backend/.venv/Scripts/python.exe -m pytest backend/app/tests/ai --confcutdir=backend/app/tests/ai -q -o faulthandler_timeout=30` | PASS: 108 tests, 7 Pydantic/Python deprecation warnings, 2.87 s. Mocked provider and repository sources. Backend conftest deliberately excluded. |
| `backend/.venv/Scripts/python.exe -m pytest tests/unit/test_repository_repository.py -c backend/pytest.ini --confcutdir=tests -q` | PASS: 7 mocked repository tests, 0.63 s. An initial command accidentally registered pytest-asyncio twice; corrected command passed. |
| `backend/.venv/Scripts/python.exe -m pip check` | PASS: no broken installed requirements; not a clean-install or security audit. |
| AST parse of tracked Python source | FAIL: `shared/__init__.py` line 1 has malformed quoting. Other inspected Python files parse; compilation is not behavior verification. |
| `backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini heads` | One head: `c7d2a9e4f1b3`. |
| Local infrastructure probe | PASS outside sandbox: PostgreSQL SELECT 1, read-only version/table queries, Redis PING. DB revision matches head. No upgrade/downgrade performed. |
| FastAPI import / OpenAPI construction | PASS with explicit PYTHONPATH: 28 paths / 31 route-method declarations. Does not prove network-served startup or OAuth. |
| Full backend API/database tests | NOT RUN: fixture creates/writes DB at collection and mixes live GitHub calls; Day 1 kept database access read-only. Requires isolated test DB/Redis and opt-in live-test separation. |
| Frontend behavioral/E2E tests | No script or suite found. No browser happy-path or failure-path validation claimed. |
| Coding branch tests | Files inspected, not run in active checkout. No safety/completion certification of Week 5. |
| GitHub OAuth/private repo/Gemini smoke | NOT RUN. Credential presence is not proof of valid access or supported models. |

Sandboxed Python test processes stalled before collection; they were stopped,
then the same meaningful checks passed with approved execution outside the
sandbox. Infrastructure connection failures in sandbox similarly resolved on
approved read-only retry. These are environment restrictions, not project test
failures. No new packages were installed to obtain passing results.

## Day 1 completion boundary

The audit/planning deliverables are complete, with verification limits recorded
above. This does not certify application completion. The next action is approval
of the specific Day 2 proposal and sprint scope in `SPRINT_PLAN.md`; implementation
has intentionally not begun.
