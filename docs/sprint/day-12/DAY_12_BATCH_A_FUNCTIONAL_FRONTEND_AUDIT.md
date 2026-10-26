# Day 12 Batch A — Functional Frontend Audit

## Scope and audit basis

This is a discovery-only audit of the active checkout. No production component, API contract, database model, or test was changed. Visual screenshots and historical completion reports were treated as context; the checked-out source and executable checks were treated as the source of truth.

### Branch safety

| Item | Verified value |
| --- | --- |
| Active branch | `codex/day-12-functional-audit` |
| Starting commit | `43869c7db6cd1b342ad2d81979679e8aa8d30ce1` |
| Starting commit subject | `Merge pull request #70 from Hitesh-1501/codex/day-11-batch-a` |
| Baseline | Clean, current `develop`; local `develop` and `origin/develop` resolved to the same SHA before branch creation |
| Starting working tree | Clean |
| Branch creation | The required Day 12 branch did not exist and was created once from the verified baseline |
| Additional Day 12 branches | None created |

### Documents inspected

- `docs/sprint/day-1/README.md`, `FEATURE_MATRIX.md`, and `SPRINT_PLAN.md`
- `docs/architecture/README.md`, `docs/api/README.md`, and `docs/ai/README.md`
- Day 10 Section 09 visual/state/accessibility audits
- All available Day 11 Batch A–F/final motion audit files and the manual browser checklist
- `DevPilot_Final_Requirements (1).md`, `DevPilot_Current_Status.md`, and `DevPilot_Final_10_Day_Plan.md`
- `DevPilot_Theme_UI_Rules.md`, `DevPilot_Visual_Design_Requirements.md`, `DevPilot_UI_Behavior_And_States.md`, and `DevPilot_Quality_And_Safety_Rules.md`
- React routes, pages, components, stores, query hooks, API clients, utilities, styles, and frontend tests
- FastAPI routers, services, repositories, schemas, workflow/publication safeguards, and relevant test sources

The requested Week 1–5 completion documents were not present under the names/locations searched in this checkout. That is a documentation gap, not evidence that the corresponding implementation is absent.

## Verification boundary

The classification used throughout this audit is intentionally conservative:

- **WORKING** means an appropriate deterministic test or browser interaction directly verified the behavior.
- **IMPLEMENTED, UNVERIFIED** means the path exists in source but this pass did not establish end-to-end behavior.
- **BROKEN**, **INCOMPLETE**, and **MISLEADING** require reproducible or strong source evidence.
- **INTENTIONALLY DISABLED** covers explicitly unsupported capabilities such as OpenAI selection and host-side generated-code execution.

The frontend has useful deterministic unit/contract tests, but it has no installed browser interaction harness. Nine of the 26 `*.test.mjs` files primarily inspect source text with `readFileSync`/`readFile`; those tests can protect structure but cannot prove focus, routing, browser history, or network behavior.

## Actual route inventory

All routes are declared in `frontend/src/app/App.tsx`.

| Access | Path | Component / identity notes |
| --- | --- | --- |
| Public | `/` | `HomeRoute`; landing when signed out, redirect to `/dashboard` when authenticated |
| Public | `/login` | `LoginPage` |
| Public | `/auth/github/callback` | `GitHubCallbackPage`; OAuth code/state exchange |
| Protected onboarding | `/onboarding/configuration` | Account/provider configuration |
| Protected onboarding | `/onboarding/repository-access` | Repository selection |
| Protected onboarding | `/onboarding/repository-permissions` | Saved repository permission inspection |
| Protected onboarding | `/onboarding/project-configuration` | Branch/model/notification configuration |
| Protected onboarding | `/onboarding/ready` | Completion actions |
| Protected | `/dashboard` | Dashboard |
| Protected | `/repositories` | Repository list |
| Protected | `/repositories/:repositoryId` | Repository overview |
| Protected | `/repositories/:repositoryId/branches` | Same details component, branches tab |
| Protected | `/repositories/:repositoryId/settings` | Same details component, settings tab |
| Protected | `/repositories/:repositoryId/issues` | Repository-scoped issues |
| Protected | `/issues` | All issues |
| Protected | `/issues/:repositoryId/:issueNumber` | Issue detail |
| Protected | `/issues/:repositoryId/:issueNumber/analysis` | Saved/new AI analysis |
| Protected | `/issues/:repositoryId/:issueNumber/engineering-plan` | Engineering plan versions and approval |
| Protected | `/issues/:repositoryId/:issueNumber/workflow` | Workflow start or exact saved run |
| Protected | `/engineering-plan` | `WorkflowsListPage`; the route name is legacy/misaligned with the rendered AI Workflow list |
| Protected | `/reports` | Reports and saved-run filters |
| Protected | `/reports/:runId` | Report detail bound to run identity |
| Protected | `/notifications` | Persisted notifications |
| Protected | `/settings` | Supported settings and repository configuration links |
| Protected | `/profile` | GitHub identity and persisted/cached analytics |
| Fallback | `*` | Redirects to `/` |

### Query-parameter identity

- Analysis: `analysis`; development fixture support is separately gated.
- Engineering plan: `plan`, `view`, `analysis`; development fixture support is separately gated.
- Workflow: `runId`, `plan`, `view`, `task`, `file`, and `start`.
- Reports: `status`, `repository`, `from`, `to`, `q`, `sort`, `direction`, and `page`.
- Report detail: `from` preserves the originating view.
- Repository list: search state is supported by the screen; repository identity remains the path parameter.

Workflow stages are **views inside one workflow route**, not separate routes. Supported saved views include Overview, Repository Understanding, Task Breakdown, Coordinator, Coding Agent, Code Changes/Diff, Impact, Testing, Review, Documentation, Publication, Completed, and Failed. Activity History is the shared side panel for a selected run.

## Screen-by-screen functional findings

### Public, authentication, and onboarding

- Landing anchor navigation, authentication CTAs, OAuth exchange, protected-route redirection, splash session behavior, and classified auth errors are implemented. Browser behavior remains unverified in this pass.
- Authentication routes use the existing auth store and authenticated client. Account-scoped cache clearing and session-expiry messaging have deterministic coverage.
- Onboarding validates provider choice, repository selection, permissions, branch existence, model configuration, and backend-confirmed save state.
- **D12-A-002:** merely opening Repository Access calls `getAllRepositories()`, which first calls `syncRepositories()` (a POST/mutation) from an effect. This makes route entry mutate persisted/external state and can be replayed in development Strict Mode.
- **D12-A-005:** several exit dialogs promise sign-out, but `useBrowserBackGuard.confirmLeave()` only navigates to `/login`. Repository Access also says progress will be lost but navigates to `/`, which redirects an authenticated user to the dashboard without clearing saved onboarding state.
- **D12-A-007:** the repository picker advertises ARIA listbox semantics but lacks the expected Arrow Up/Down, Home/End, and active-option focus behavior.

### Shared shell, sidebar, header, and account menu

- Route highlighting, mobile drawer state, account dropdown, profile navigation, logout, repository search, notification count, keyboard Escape/focus restoration helpers, and reduced-motion styles are implemented.
- Deterministic tests cover several shared keyboard and safe-navigation helpers. Current viewport behavior still requires authenticated browser acceptance.
- No sidebar navigation entry was found that starts workflow execution. Header “Analyze Issue” navigates to the issues screen.

### Dashboard

- Dashboard metrics, connected repositories, recent issues/workflows, quick actions, active-run links, loading, partial-data, error, and refresh states map to `applicationApi` reads.
- Values are backend-derived; no unsupported dashboard metric was found.
- End-to-end freshness and partial API failure behavior require an authenticated backend/browser session.

### Repositories

- List search, language filter, sync, repository selection, detail tabs, branch links/copy, issue links, and configuration validation are implemented.
- Sync is explicit on the main repository list, with pending/error feedback.
- **D12-A-001 (P1):** the UI saves and describes `configured_branch` as the workflow base, but workflow source pinning and publication use `repository.default_branch`. A non-default configured branch can therefore be ignored by core execution.
- **D12-A-006:** backend repository search filters `Repository.name` only. Owner/full-name searches implied by common repository identity are not matched.

### Issues, AI Analysis, and Engineering Plan

- Repository/issue identities are path-bound and are sent to issue, analysis, and plan APIs.
- Search/status filters, sync/refresh, analysis history, bounded generation, plan regeneration, review/approval/rejection, and exact plan selection are implemented.
- Mutation pending states disable duplicate submissions. Provider errors are classified; HTTP 402 is preserved rather than treated as a transient network failure.
- Live Gemini and live GitHub synchronization were not invoked; provider outcomes are **EXTERNAL VERIFICATION REQUIRED**.

### AI Workflow and Coding/Post-change agents

- Start uses an approved selected plan; saved run IDs, task IDs, view, selected file, and historical views are URL-bound.
- Stage selection reads saved state and does not itself call an execution mutation.
- Backend routes re-check ownership, approval, task dependencies, pinned revision, authorized path scope, proposal digest, and publication binding.
- Coding, impact, testing, review, documentation, publication, cancellation, retry, and reconciliation actions have explicit mutations and pending guards.
- `not_run` testing is distinct from passed/completed testing. No host execution of generated commands occurs without a configured controlled runner.
- Unknown publication outcomes have a reconciliation path rather than an unconditional repeat.
- **D12-A-003 (P1):** `PublicationPanel` initializes human-decision, commit-message, acknowledgement, typed confirmation, and dialog state from one run but does not reset them when `runId` changes. Switching runs while retaining the same panel can expose stale human input in another run. Backend digest/approval checks reduce destructive risk but do not make cross-run UI state acceptable.
- Live coding/provider execution and GitHub publication were not used.

### Reports and report details

- Saved workflow data powers metrics, stage chart, filters, search, sorting, pagination, refresh, and detail navigation.
- Date range validation blocks invalid submission.
- **D12-A-004:** report state is initialized from URL parameters only once, while a later effect continuously writes local state back using `replace`. Browser back/forward or external query changes can be overwritten rather than restored.
- **D12-A-008:** sortable headers do not expose `aria-sort`, so assistive technology cannot determine current order.

### Notifications

- Categories, unread filter, date filter, pagination, refresh, mark-one/read-and-open, mark-all-read, destination normalization, and empty/error states are implemented.
- Safe destination parsing and notification presentation utilities have deterministic tests.
- **D12-A-008:** tabs point at `notification-feed-panel`, but the target is not marked as a `tabpanel` or labelled by the active tab.

### Profile

- Authenticated GitHub identity, persisted analytics snapshots, repository activity series, range selection, refresh, stale/error presentation, and cache metadata are implemented.
- Commit/PR/issue mapping has deterministic tests. Completeness of GitHub-observed activity remains provider-dependent and therefore requires external read-only verification.

### Settings

- Provider display, API-key validation/save flow, repository groups, repository configuration links, keyboard tab behavior, error states, and disabled unsupported controls are implemented.
- OpenAI selection, theme switching, and global notification preferences are intentionally unavailable. The UI does not expose a fabricated general Settings save.

## Forms, filters, sorting, and duplicate guards

| Area | Audit result |
| --- | --- |
| Required fields | Onboarding, repository configuration, plan review, task execution, and publication forms validate required values in the UI and again in backend services |
| Pending guards | Important mutations expose pending flags/refs and disable repeat actions; backend idempotency/digest checks protect workflow/publication paths |
| Error restoration | Most data screens retain previously loaded data and show retryable errors; forms retain local input on a failed mutation |
| Filters | Repository, issues, reports, notifications, and workflow list filters are implemented; report browser-history synchronization is defective |
| Sorting | Reports sorting is backend-bound and visually indicated; missing `aria-sort` is an accessibility gap |
| Back navigation | Query-bound workflow/report-detail identity is implemented; Reports local/URL state has a back/forward defect |
| Keyboard submit | Standard forms use `onSubmit`; listbox semantics and a few table/tab announcements remain incomplete |

## Frontend-to-backend contract trace

| Domain | Frontend client | Backend router/service | Contract assessment |
| --- | --- | --- | --- |
| Auth/session | `authApi.ts`, `authenticatedClient.ts` | `api/v1/auth.py` | Refresh/logout/me/exchange mapped; classified 401/session handling implemented |
| GitHub repositories/config | `githubApi.ts` | `api/v1/github.py`, repository/configuration services | Ownership checks and validation present; configured branch is not consumed by workflow/publication (D12-A-001) |
| Issues | `issuesApi.ts` | `api/v1/issues.py` | Repository/issue identity passed and ownership checked; live synchronization not invoked |
| Analysis/plan | `analysisApi.ts`, `engineeringPlanApi.ts` | issue/plan services and issue routes | Version/history/status contracts align; provider execution external |
| Workflow/coding | `workflowApi.ts` | `api/v1/workflows.py`, `workflow_service.py` | Run/task ownership, prerequisites, scope and saved results present |
| Post-change/publication | `workflowApi.ts` | workflow/post-change/publication services | Explicit actions, digest binding, approval, PUBLISH confirmation and reconciliation present; cross-run local UI state defect remains |
| Dashboard/profile/reports/notifications/settings | `applicationApi.ts`, `profileApi.ts` | `api/v1/application.py` | Read/mutation endpoints align with rendered screens; provider freshness external |

No missing authorization check was established from the reviewed API boundaries. Workflow routes consistently retrieve an owned run/repository before returning or mutating saved state. This is a source finding, not a penetration test.

## Critical workflow safety assessment

| Safety requirement | Assessment |
| --- | --- |
| Viewing a stage never starts execution | Source and frontend contract tests support this; no execution call is made by stage selection. Browser verification pending. |
| Missing prerequisites cannot be bypassed | Enforced in frontend availability and backend services; backend tests exist but could not run in this environment. |
| Duplicate pending mutations guarded | Implemented with mutation pending state/refs and backend idempotency or state validation. |
| Plan/task snapshot binding | Implemented and persisted. |
| `not_run` is not shown as passed | Implemented and directly covered by deterministic presentation tests. |
| Gemini 402 is not blindly retried | Error classifier preserves billing errors; deterministic tests passed. |
| Run/task saved results isolated | IDs are route/query/API-bound; no cross-account data leak found. Publication local form state can leak across selected runs (D12-A-003). |
| Publication approval binds exact proposal | Backend digest/version binding is present. |
| Publication needs final explicit confirmation | Checkbox/typed `PUBLISH`/dialog plus backend approval are present. |
| Uncertain GitHub result reconciled | Dedicated reconciliation state/action exists. |

The configured-branch mismatch (D12-A-001) is the most important core-contract finding. It does not bypass approval, but it can bind the approved workflow to the wrong source branch.

## Responsive and accessibility findings

- Source styles contain desktop/tablet/mobile breakpoints and reduced-motion fallbacks for shared navigation, landing, workflow, tables, diffs, charts, and dialogs.
- Mobile drawer focus trapping/restoration, account-menu Escape handling, Settings tab keyboard movement, publication-dialog focus, and focus-visible styling have deterministic helper/contract coverage.
- Static findings remain for repository-listbox keyboard semantics, notification tabpanel semantics, and report sort announcement.
- An in-chat browser was attempted against the local Vite server, but the isolated browser could not reach `127.0.0.1:5173` and returned `ERR_CONNECTION_TIMED_OUT`. No viewport screenshots or manual results are claimed for 1440, 1024, 768, or 390 px.

## Existing checks run

| Check | Result |
| --- | --- |
| Frontend Node tests (`node --test` over all 26 test files) | **PASS — 158/158**, 0 failed |
| Frontend production build (`npm.cmd run build`) | **PASS** — 2,081 modules; existing size advisories include ~493 kB CSS and ~755 kB JS chunks |
| Frontend ESLint (`npm.cmd run lint`) | **PASS** |
| Safe backend AI test command from `AGENTS.md` | **BLOCKED BEFORE COLLECTION** — `backend/.venv` resolves a `pytest` namespace but has no `pytest.__main__`/executable |
| Authenticated browser verification | **UNAVAILABLE** — in-chat browser could not reach the local Vite endpoint |
| Live GitHub/Gemini/publication | **NOT RUN BY DESIGN** |

Backend source contains 80 test files and approximately 495 `test_` functions, including API/workflow safety coverage, but they are not reported as passing in this audit because the checked-in virtual environment could not execute pytest. The root `tests/` stubs were not substituted.

## Priority-ranked defects

| Priority | ID | Finding | Confidence | Planned batch |
| --- | --- | --- | --- | --- |
| P1 | D12-A-001 | Configured repository branch is ignored by workflow pinning/publication | High-confidence source finding | B |
| P1 | D12-A-003 | Publication form/confirmation state can persist across run selection | High-confidence source finding | B |
| P2 | D12-A-002 | Repository Access route entry triggers repository sync mutation | High-confidence source finding | B |
| P2 | D12-A-004 | Reports URL state does not restore on back/forward | High-confidence source finding | C |
| P2 | D12-A-005 | Onboarding exit promises sign-out/progress loss but only navigates | Confirmed source/UI mismatch | C |
| P2 | D12-A-007 | Repository listbox lacks expected composite keyboard behavior | High-confidence accessibility finding | D |
| P2 | D12-A-008 | Notification tabs and report sorting expose incomplete semantics | High-confidence accessibility finding | D |
| P3 | D12-A-006 | Repository search matches name only, not owner/full identity | High-confidence source finding | C |

No P0 was established. The detailed evidence and proposed tests are in `DAY_12_DEFECT_BACKLOG.md`.

## Known limitations and external verification

- GitHub OAuth, repository freshness, rate limiting, provider permissions, commit completeness, and publication results require authorized external verification.
- Gemini generation, model availability, billing, and quota were not called.
- Controlled test-runner behavior was not executed; without a configured runner, `not_run` is the correct state.
- Browser layout/focus/back-forward checks are pending because the in-chat browser could not reach the local server.
- Backend integration tests are pending repair of the local test environment; no dependencies were installed during this audit.
- OpenAI provider selection, theme switching, and global notification preferences remain intentional limitations.

## Recommended Day 12 work order

1. **Batch B — safety and mutation correctness:** make configured branch the single persisted execution base; reset/key publication form state per run; separate onboarding repository reads from explicit sync writes; add backend/frontend regressions.
2. **Batch C — navigation and contract correctness:** make Reports URL the restorable source of truth; align onboarding exit behavior/copy; broaden repository search only within the existing endpoint contract.
3. **Batch D — accessibility and responsive interaction:** implement listbox keyboard behavior (or use simpler radio semantics), complete notification tabpanel labelling, expose `aria-sort`, then verify focus and overflow in a real authenticated browser.
4. **Batch E — final acceptance:** run restored backend integration tests, all frontend checks, authenticated viewport/back-forward/deep-link scenarios, and safe deterministic success/failure fixtures. Keep live provider/publication checks separately authorized.

Stop condition met: this audit did not begin Batch B and did not alter production functionality.
