# Day 12 — Interaction Inventory

## Reading this inventory

This inventory groups closely related controls so it remains reviewable while covering every important user action. **Implemented, unverified** means the handler/API path exists but was not exercised end-to-end in a browser during this pass. “Unit working” means the relevant pure utility or state transition was directly covered by the passing Node suite; it does not promote the whole UI flow to end-to-end WORKING.

## Public, authentication, and onboarding

| Screen / source | Controls and handler | Dependency / validation / states | Classification and evidence | Defect |
| --- | --- | --- | --- | --- |
| Landing (`LandingPage`) | Header anchors, Learn More, Get Started, Login, Connect GitHub, workflow CTA; navigation/section-scroll handlers | Local anchor/route navigation; reduced-motion-aware scrolling | Implemented, unverified; source/contract tests pass, no browser run | — |
| Login (`LoginPage`) | Continue with GitHub, return-home | `beginGitHubLogin`; auth error classifier; pending/disabled/error feedback | Implemented, unverified; classifier unit tests pass | — |
| OAuth callback (`GitHubCallbackPage`) | Automatic code/state exchange, retry/return | `/auth/github/exchange`; validates callback inputs and handles session/error states | Implemented, unverified; external OAuth required | External verification |
| Account configuration | Provider radio cards, continue, cancel/back | Authenticated onboarding state; OpenAI stays disabled; confirmation dialog | Implemented, unverified | D12-A-005 |
| Repository access (`RepositoryAccessPage.tsx`) | Search, repository selection, show all, refresh/retry, continue, exit | `loadRepositories` → `getAllRepositories`; selection required; loading/error/empty states | Implemented, unverified; selection semantics need browser testing | D12-A-002, D12-A-005, D12-A-007 |
| Repository permissions | Refresh checks, previous/continue, cancel | GitHub permission reads; blocks insufficient/missing selection; error recovery | Implemented, unverified; live GitHub read required | D12-A-005 |
| Project configuration | Branch/model/notification fields, validate/save, previous/continue, cancel | Branch list and `/project-configuration/validate`; save only after validation; pending guard | Implemented, unverified | D12-A-001, D12-A-005 |
| Ready | Open repository, dashboard, completion navigation | Saved configuration and selected repository | Implemented, unverified | — |

## Shared application shell

| Screen / source | Controls and handler | Dependency / validation / states | Classification and evidence | Defect |
| --- | --- | --- | --- | --- |
| Sidebar / mobile drawer | Seven route links, active state, drawer open/close, close after navigation | React Router; focus trap/restoration; Escape; responsive CSS | Implemented, unverified; helper/contract tests pass | Browser acceptance pending |
| Header search | Repository query/input, submit/result navigation | Stored repository read/search; empty/error/result states | Implemented, unverified | D12-A-006 |
| Notification header action | Open notifications and unread count | Application summary API | Implemented, unverified | — |
| Account menu | Toggle, Profile, Settings, Logout, Escape/outside click | Auth store logout; focus restoration | Implemented, unverified; keyboard source tests pass | — |
| Session handling | Protected redirect and expired-session notice | Authenticated client refresh, account-cache clearing | Unit working for classification; full redirect implemented, unverified | — |

## Dashboard, repositories, and issues

| Screen / source | Controls and handler | Dependency / validation / states | Classification and evidence | Defect |
| --- | --- | --- | --- | --- |
| Dashboard | Analyze Issue, refresh/retry, metric cards, View all, repository/issue/workflow rows, quick actions | `getDashboard`; loading/partial/error/empty/refresh feedback | Implemented, unverified | — |
| Repository list | Search, language filter, explicit sync, reset, repository row/details | stored list GET and explicit sync POST; pending sync guard; result/empty/error states | Implemented, unverified | D12-A-006 |
| Repository overview | Overview/Branches/Settings tabs, issue/repository links | `repositoryId` path identity and stored/GitHub reads | Implemented, unverified | — |
| Repository branches | Search/filter branch, open GitHub, copy branch | GitHub branch read; clipboard feedback; long names styled | Implemented, unverified; clipboard utility tests pass | — |
| Repository settings | Branch/model fields, validate/save, manage links | Configuration validation/save endpoints; branch existence; pending/error/success | Implemented, unverified | D12-A-001 |
| Issues list | Search, state/priority filters, repository scope, refresh/sync, reset, pagination/rows | issues API with repository identity; loading/error/empty states | Implemented, unverified; GitHub sync external | — |
| Issue detail | Back, open GitHub, Analyze, View plan/workflow | repository + issue path parameters; issue read | Implemented, unverified | — |

## AI analysis and engineering plan

| Screen / source | Controls and handler | Dependency / validation / states | Classification and evidence | Defect |
| --- | --- | --- | --- | --- |
| AI Analysis | History selection, Run/Retry, Refresh, View plan | analysis query identity and create/read endpoints; pending dedupe; 402 preserved | Implemented, unverified; deterministic state/error tests pass | External provider verification |
| Engineering Plan | Plan history, tabs, Regenerate, Refresh, Review Plan, View analysis | exact plan/analysis query identity; regeneration mutation; loading skeleton/error/timeout | Implemented, unverified | External provider verification |
| Plan review | Approve, reject, rationale, back/next | current completed plan only; explicit review mutation; duplicate disabled | Implemented, unverified; backend source enforces gates | — |
| Approved plan | Open workflow, task breakdown, back | exact approved plan ID passed to workflow route/start | Implemented, unverified | — |

## Workflow list and saved run workspace

| Screen / source | Controls and handler | Dependency / validation / states | Classification and evidence | Defect |
| --- | --- | --- | --- | --- |
| AI Workflow list (`/engineering-plan`) | Search, status tabs, sort, run rows | workflow list GET; local filters/sort; saved run link | Implemented, unverified | Route name is legacy, not a functional defect |
| Workflow start | Plan selector/start action | exact approved plan; backend duplicate/run binding checks; pending guard | Implemented, unverified; backend tests exist but were not executable | D12-A-001 |
| Run selector/history | Select saved run, return current, cancel | `runId` query; owned run GET/cancel mutation; historical runs read-only | Implemented, unverified | D12-A-003 affects publication subview |
| Execution stages | Select/toggle stage, mobile expand | `view` query only; derived persisted statuses; no mutation on selection | Unit/contract working for no auto-run; browser unverified | — |
| Activity History | Mobile toggle, expand long event, independent scroll | persisted events newest first; timestamps/statuses | Implemented, unverified | — |
| Overview | Open current stage, view tasks | derived saved run/task state | Implemented, unverified | — |
| Repository Understanding | Inspect evidence, approve/request clarification where supported | saved evidence/scope revision; explicit mutation only | Implemented, unverified | — |
| Task Breakdown | Inspect Task | `runId`, `task` query; saved task/detail | Implemented, unverified | — |
| Coordinator | Open eligible task/stage | backend-derived dependencies/readiness/counts | Implemented, unverified | — |
| Coding Agent | Run/retry task, inspect files/results | task execution mutation; scope, baseline, dependency and duplicate checks | Implemented, unverified; provider external | D12-A-001 |
| Code Changes | Search/filter proposed files, select file, open diff | saved task/file query identity; no repository write | Implemented, unverified | — |
| Diff Viewer | Select file/task, unified/split view, horizontal scroll | trusted originals + saved unified patches | Utility working for diff parsing; UI implemented, unverified | — |
| Impact Analysis | Run/retry/open next | explicit post-change mutation; validated proposals required | Implemented, unverified | External provider verification where applicable |
| Testing Agent | Explicit run/inspect result | controlled-runner availability; honest `not_run`; no arbitrary host command | Presentation unit working; runner path unverified | Intentional when no runner configured |
| Review Agent | Run/retry, inspect impact/testing | explicit mutation; permanent/transient errors classified | Implemented, unverified | External provider verification |
| Documentation Agent | Run/retry, edit/save draft | prerequisite review/impact/testing evidence; explicit mutation | Implemented, unverified | — |
| Publication review | Review decision/rationale, save documentation, prepare, approve | exact proposal/draft digest; validation and pending guard | Implemented, unverified | D12-A-003 |
| Publication confirmation | Acknowledge not-run tests, commit summary, type `PUBLISH`, open/cancel/confirm dialog | approved lifecycle state, exact confirmation, backend revalidation | Implemented, unverified; safety contract tests pass | D12-A-003 |
| Publication recovery | Reconcile uncertain result, retry safe prerequisite | dedicated reconcile endpoint; no blind repeat of GitHub write | Implemented, unverified | External GitHub verification |
| Completed / Failed | Navigate saved evidence, safe retry where eligible | persisted terminal/current state | Implemented, unverified | — |

## Reports, notifications, profile, and settings

| Screen / source | Controls and handler | Dependency / validation / states | Classification and evidence | Defect |
| --- | --- | --- | --- | --- |
| Reports | Search form, status/repository/date filters, apply/reset, sortable headers, page controls, refresh, row open | reports GET; date validation; URL parameters; loading/error/stale data | Implemented, unverified | D12-A-004, D12-A-008 |
| Report details | Back to preserved report view, open workflow/stage | `runId` path and `from` query; saved record only | Implemented, unverified | — |
| Notifications | Category tabs, unread/date/category filters, reset, refresh, pagination | application notifications GET; URL/local filters | Implemented, unverified; tab-key utility/contract tests pass | D12-A-008 |
| Notification actions | Open/mark one read, mark all read | mark-read mutations; disabled/pending; safe destination resolver | Utility working; mutation UI implemented, unverified | — |
| Profile | Range selector, refresh, repository/activity cards | profile snapshot/refresh APIs; cache/stale/error/partial states | Implemented, unverified; aggregation/mapping unit tests pass | External GitHub completeness |
| Settings provider | Tabs, reveal/copy API-key state, validate/save current Gemini key | settings endpoints; validation/pending/success/error | Implemented, unverified; no secret printed | — |
| Settings unavailable options | OpenAI, theme, global notification preferences | No supported API/control | Intentionally disabled and labelled | Intentional limitation |
| Settings repositories | Configured/other tabs, search, Configure/Manage links | application repositories read; route navigation | Implemented, unverified; keyboard helper tests pass | — |

## API and state ownership summary

| Action type | Primary state owner | API behavior | Retry rule |
| --- | --- | --- | --- |
| Page reads | Component/TanStack Query or bounded local request state | Authenticated GET with ownership filtering | Safe reads expose manual retry; bounded query retries only |
| Repository/issue sync | Explicit user action except D12-A-002 | POST then invalidation/reload | Disabled while pending; route-effect sync must be removed |
| Analysis/plan generation | Mutation + persisted history | POST creates saved version | No duplicate pending execution; permanent/provider billing errors not blindly retried |
| Workflow/task/agent execution | Run/task-bound mutations | Backend revalidates status, dependency, scope and IDs | Explicit retry only when persisted state says retryable |
| Human review/publication | Local form + run lifecycle + backend digest | Separate review, documentation, prepare, approve, publish, reconcile mutations | Never automatic; final write requires explicit confirmation |
| Notification/read actions | Local pending ID + backend persisted record | Mark-one/all mutations | Prevent repeated pending action; preserve safe destination |

## Verification gaps that are not defects by themselves

- No authenticated browser evidence was captured because the in-chat browser could not reach the local Vite endpoint.
- Backend integration tests did not collect because the checked-in virtual environment cannot execute pytest.
- GitHub/Gemini/test-runner/publication behavior remains external or environment-dependent and was deliberately not invoked.
- Responsive geometry, focus movement, browser history, and screen-reader announcements need Batch D/E browser acceptance rather than inference from CSS alone.
