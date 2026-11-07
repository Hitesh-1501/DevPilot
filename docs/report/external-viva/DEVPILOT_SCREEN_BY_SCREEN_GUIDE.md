# DevPilot Screen-by-Screen Guide

## Inventory method

The inventory is derived from `frontend/src/app/App.tsx` at commit
`28892899c5eedb2c48e02ebf0175593a854c00ae`. It contains 26 route patterns backed
by 23 unique lazy page components. Workflow stages are panels selected through
query/run state inside one workflow route; they are not separate top-level pages.

## Actual route inventory

| Screen | Route | Access | Primary page/source | Main data/API |
|---|---|---|---|---|
| Landing | `/` | public; authenticated users redirect | `landing/pages/LandingPage.tsx` | static implemented product explanation |
| Login | `/login` | public | `auth/pages/LoginPage.tsx` | `GET /api/v1/auth/github` |
| OAuth callback | `/auth/github/callback` | public handoff | `auth/pages/GitHubCallbackPage.tsx` | `POST /api/v1/auth/github/exchange` |
| Onboarding configuration | `/onboarding/configuration` | protected | `onboarding/pages/ConfigurationPage.tsx` | auth/settings state |
| Repository access | `/onboarding/repository-access` | protected | `RepositoryAccessPage.tsx` | repository GET and explicit sync POST |
| Repository permissions | `/onboarding/repository-permissions` | protected | `PermissionsPage.tsx` | repository permission/config APIs |
| Project configuration | `/onboarding/project-configuration` | protected | `ProjectConfigurationPage.tsx` | validate/save configuration |
| Ready | `/onboarding/ready` | protected | `ReadyPage.tsx` | persisted onboarding state |
| Dashboard | `/dashboard` | protected shell | `dashboard/pages/DashboardPage.tsx` | `GET /api/v1/dashboard` |
| Repository list | `/repositories` | protected | `repositories/pages/RepositoriesPage.tsx` | repository list/search/sync |
| Repository overview | `/repositories/:repositoryId` | protected/owned | `RepositoryDetailsPage.tsx` | repository/detail/config data |
| Repository branches | `/repositories/:repositoryId/branches` | protected/owned | same page, route-selected tab | branch list |
| Repository settings | `/repositories/:repositoryId/settings` | protected/owned | same page, route-selected tab | configuration/validation |
| Repository issues | `/repositories/:repositoryId/issues` | protected/owned | `IssuesListPage.tsx` | repository issue list/sync |
| All issues | `/issues` | protected | `IssuesListPage.tsx` | account-scoped issue list |
| Issue detail | `/issues/:repositoryId/:issueNumber` | protected/owned | `IssueDetailPage.tsx` | issue and comments |
| AI analysis | `/issues/:repositoryId/:issueNumber/analysis` | protected/owned | `AIAnalysisPage.tsx` | disclosure, analyses, similar solutions |
| Engineering plan | `/issues/:repositoryId/:issueNumber/engineering-plan` | protected/owned | `EngineeringPlanPage.tsx` | plan history/generate/approve/reject |
| Workflow workspace | `/issues/:repositoryId/:issueNumber/workflow` | protected/owned | `workflow/pages/WorkflowPage.tsx` | run/task/stage/publication APIs |
| AI Workflow list | `/engineering-plan` | protected | `WorkflowsListPage.tsx` | account workflow list/filter |
| Reports | `/reports` | protected | `application/pages/ReportsPage.tsx` | report projections and filters |
| Report details | `/reports/:runId` | protected/owned | `ReportDetailsPage.tsx` | saved report artifact |
| Knowledge Base | `/knowledge` | protected | `knowledge/pages/KnowledgeBasePage.tsx` | bounded knowledge search/detail |
| Notifications | `/notifications` | protected | `NotificationsPage.tsx` | list/read/read-all |
| Settings | `/settings` | protected | `SettingsPage.tsx` | account/project settings |
| Profile | `/profile` | protected | `ProfilePage.tsx` | profile analytics |

## Shared shell and state behavior

All protected routes share one `ProtectedAppShell`, `AppLayout`, sidebar, header,
session check, and connectivity gate. Lazy route changes render an in-shell
fallback rather than replacing the full application. `ProtectedRoute` blocks
unauthenticated access; backend ownership remains authoritative. TanStack Query
stores server data and invalidates affected queries after mutations; Zustand
stores authentication/account state. Account changes clear account-scoped caches.

The protected connectivity gate distinguishes offline, backend unreachable,
reconnecting, and session-expired states. Reconnection revalidates `/auth/me`.
Unsafe mutations are not replayed automatically.

## Public and onboarding screens

### Landing

The landing page introduces features, workflow steps, agents, technology, and
GitHub connection. Navigation anchors use smooth scrolling with reduced-motion
fallback. Buttons go to login/onboarding; they do not start analysis. The page is
responsive and public. An authenticated visit redirects to Dashboard.

### Login and OAuth callback

Login starts backend-owned GitHub OAuth. The callback exchanges a short-lived
handoff rather than exposing provider credentials. States include loading,
provider denial, expired/invalid handoff, network error, and retry/navigation.
OAuth state and browser binding protect against replay. Session expiry returns a
safe reason to login.

### Onboarding sequence

Configuration explains setup; Repository Access reads persisted repositories and
syncs only on an explicit click; Permissions explains/validates capability;
Project Configuration selects branch and workflow options; Ready confirms saved
setup. Native radio semantics and keyboard navigation are used for repository
selection. Leaving onboarding asks for confirmation without signing the user out.

## Core application screens

### Dashboard

Dashboard summarizes connected repositories, open issues, workflow runs,
completed workflows, recent repositories/issues/runs, and safe navigation. Data
comes from the application service rather than fabricated client metrics. The
refresh button re-fetches reads only. Cards support loading, empty, error, and
responsive states. [Current dashboard screenshot](../../assets/screenshots/current/dashboard.png).

### Repository list and global repository search

Repositories shows authorized saved records, visibility/language filters, bounded
suggestions after two characters, explicit full search, and explicit GitHub sync.
Arrow keys, Enter, Escape, click/touch, cancellation, and stale-response guards are
implemented. Sync is duplicate-click protected and never runs on mount. Current
screenshot: [current repositories view](../../assets/screenshots/current/repositories.png).

### Repository detail, branches, and settings

One page component uses route-selected overview, branch, and settings views. It
shows repository identity, visibility, language, configured/default branch,
permissions, and issue navigation. Configuration is validated before save.
Missing ownership, revoked access, rate limits, protected branch, and invalid
configuration produce actionable states.

### Issues list and detail

Issues can be viewed account-wide or within a repository. Filters and pagination
are URL/data-aware. Sync is explicit. Detail shows the synchronized body and
metadata; comments are read live best-effort. Analysis navigation does not start
AI. Unauthorized/revoked repository access fails at the API boundary.

### AI Analysis

The page displays issue evidence separately from AI inference, analysis history,
severity, confidence, possible cause, affected areas, and recommendations. Private
repositories require a saved disclosure decision before external AI. Similar
solutions are fetched without an AI call; the user explicitly selects up to three
IDs and explicitly starts analysis. Duplicate and stale responses are guarded.

### Engineering Plan and plan decision

The plan page renders append-only versions, approach, tasks, dependencies,
testing, rollback/risk/impact evidence, and approval state. Regeneration has
loading, timeout, retry, and duplicate-click protection. Approval/rejection is an
immutable human decision bound to the plan/source/task digest. Starting a workflow
uses the selected latest approved version, not an older run.

## AI Workflow screens and panels

### Workflow list

The list supports search, status tabs, sort, task progress, current stage, update
time, and truthful status cards. Selecting a run opens its exact issue route with
`runId`; history remains readable. Status derives from persisted lifecycle data,
not the selected view.

### Workflow workspace

The desktop workspace has execution timeline, selected stage content, and
independently scrolling newest-first Activity History. Responsive layouts collapse
these columns. Selected stage and actual current stage are distinct. Opening a
stage never executes it.

Workspace views include:

| View/panel | Purpose and actions | Truthful states |
|---|---|---|
| Overview | approved task snapshot, rules, next eligible action | saved, pending, blocked, cancelled |
| Repository Understanding | analyzed files, revision, verified evidence and AI findings | verified/unverified separated |
| Task Breakdown | tasks, numbering, dependencies, category, priority, readiness | ready/waiting/blocked/completed |
| Coordinator | ordered queue and counts | ready/executing/waiting/blocked/completed |
| Task detail | description, criteria, files, dependencies, next action | never auto-executes |
| Coding Agent | authorized scope and explicit run/retry | ready/running/saved/failed/blocked/cancelled |
| Code Changes / Diff | file versions and unified patch | create/modify/delete, added/removed lines |
| Impact Analysis | changed-file evidence, relationships, manifests, risks | unsupported/unknown explicit |
| Testing Agent | command/environment evidence and recommendations | executed result or `not_run` |
| Review Agent | evidence-linked findings and retry | completed/failed with history |
| Documentation Agent | PR draft, testing notes, limitations | pending/blocked/draft/completed |
| Publication Agent | binding, review, approval, confirmation, result | approval pending/uncertain/published |
| Terminal outcome | saved workflow result and next actions | completed/failed/cancelled accurately |

### Publication interaction

Publication edits are run-specific. Switching runs resets confirmation,
acknowledgement, dialog and pending state. Review, documentation, preparation,
approval, execution, and reconciliation are distinct endpoints. Tests not run must
be acknowledged. The user must type `PUBLISH`; keyboard focus is trapped/restored
in confirmation. No screen visit creates a branch, commit, or PR.

## Evidence and application screens

### Reports and report details

Reports provides status/repository/date filters, URL-backed sorting/pagination,
lifecycle metrics, success trend, stage distribution, and refresh. Metrics derive
from saved milestones, not merely coding completion. Report Details loads the
versioned evidence-linked artifact; missing/stale artifacts are explicit and are
not generated automatically by navigation. Current screenshot:
[reports view](../../assets/screenshots/current/reports.png).

### Knowledge Base and Similar Solutions

Knowledge search is account/repository scoped, bounded, and public-review evidence
only. The page independently models loading, data, empty, error, timeout, retry,
unauthorized, and unavailable. A request timeout/AbortController prevents infinite
skeletons and late overwrite. Similar Solutions is a panel in analysis, not a
separate route. Preview/selection makes no AI call; selected IDs are sent only on
explicit Analyze. Private knowledge remains policy-blocked.

### Notifications

Notifications uses one accessible tablist for categories/status and supports
read/read-all mutations with accurate feedback. It preserves loading/empty/error,
keyboard Arrow/Home/End behavior, stable focus, and account isolation.

### Settings

Settings presents account/GitHub, AI provider, repository configuration,
notification, and appearance information supported by current contracts. Tabs are
keyboard operable. Configuration validation remains server-authoritative. Current
screenshot: [current settings view](../../assets/screenshots/current/settings.png).

### Profile

Profile shows GitHub-backed identity and cached analytics, including repository
activity series for commits, pull requests, and issues when available. Missing or
partial GitHub activity is labeled rather than fabricated. Date range, loading,
partial failure, and responsive chart behavior are supported.

## Cross-screen state matrix

| State | Presentation rule |
|---|---|
| Loading | skeleton/status only during an active request |
| Empty | explanatory illustration/message and safe navigation/refresh |
| Error | classified message; retry only when safe |
| Timeout | distinct from domain failure; explicit retry |
| Offline | protected interaction blocked, session retained |
| Reconnecting | backend/session revalidation before restore |
| 401 | cache cleared and session-expired login reason |
| 403 | permission message; no hidden escalation |
| 402 | Gemini billing/quota detail preserved safely |
| 429 | rate-limit guidance; no unsafe mutation replay |
| Cancelled | persisted terminal/historical state |
| Reduced motion | transforms/transitions minimized |

## Screenshot evidence and limitation

Only four current captures are tracked: Dashboard, Repositories, Reports, and
Settings. Historical target/audit images are not treated as current release
screens. The final authenticated 1440/1024/768/390 browser acceptance remained
blocked in the final audit; build or source inspection is not substituted for
rendered evidence.

