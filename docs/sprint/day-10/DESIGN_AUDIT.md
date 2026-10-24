# Day 10 design audit

## A. Visual identity

The implementation source is `frontend/src/styles/dark.css`, `theme.css`, and `typography.css`. The established layers are `#0D1117` background, `#010409` sidebar, `#161B22` primary surface, and `#1C2128` secondary surface. Indigo `#4F46E5` is primary, violet `#8B5CF6` supports AI emphasis, and cyan `#06B6D4` is the accent. Semantic success, warning, error, and info tokens and agent colors already exist. Use these variables instead of repeating hex values.

The base stack names Inter; technical content needs a system monospace stack. Typography tokens span 12–36 px, but several feature styles render essential labels at 9–11 px. The radius scale is 4–24 px; existing feature screens mix radii and borders. Navigation is a fixed sidebar plus sticky header, with the sidebar compressed below 900 px and fully hidden below 600 px. Icons are predominantly Lucide, with a GitHub brand icon from react-icons. Buttons, forms, badges, and workflow indicators are feature-local rather than consistently composed from the existing shared token classes. Motion is mostly short hover/status transitions.

## B. Observed UI problems

These findings come from the current JSX/CSS and visual inspection of the rendered reference PDFs:

- The mobile breakpoint removes the only main navigation. The header's repository search accepts text but has no submit action; its displayed keyboard hint has no shortcut.
- Several screens use 9–12 px for body or control text. Long repository names, issue titles, paths, hashes, and diff lines have uneven overflow handling.
- Dashboard content puts four large metrics, three quick actions, repository cards, and two tables on one view. The metrics are persisted values, but the layout is denser than needed.
- Feature areas independently define dark blues, gradients, glowing active states, borders, inputs, and buttons. This makes onboarding, repositories, issue analysis, workflow, and supporting screens look separate.
- Workflow stages, tasks, post-change agents, documentation, and publication are stacked in many nested bordered boxes. The plan approval and final GitHub approval use similar button treatment despite different consequences.
- Publication shows a file count where the exact file list matters. Testing `not_run` is textual but needs a visibly neutral, explicit treatment. The diff viewer needs reliable narrow-width and long-line overflow.

Running-browser observations and viewport-specific defects remain separate from reference inspection.

## B.1 Reference images actually inspected

I rendered and inspected all 13 pages of `target screens.pdf`, all 6 pages of `DevPilot_exists_screens.pdf`, all 5 pages of `Flows.pdf`, and all 8 pages of `Architectures and diagrams.pdf`. I also inspected the visual design-system PNG and read the theme, visual requirements, behavior, and final requirements documents. The target PDF shows conceptual layouts and states; its later testing/review/PR screens are sections of the implemented workflow, not evidence of separate routes. Project vision and architecture diagrams describe the lifecycle, while current routes and API behavior define the supported implementation.

| Target image | Actual route(s) | Current layout compared with target | Structure to retain or change |
| --- | --- | --- | --- |
| p2 public hero | `/` | Multi-section landing exists; target has a strong single hero and restrained lifecycle narrative | Retain OAuth CTA; simplify section hierarchy and decorative cards |
| p3 login and onboarding sequence | `/login`, `/auth/github/callback`, `/onboarding/*` | Current sequence has separate pages and a stepper, but each step relies on its own dense card styling | Retain OAuth, repository validation, step order; use one consistent progress and decision layout |
| p4 dashboard | `/dashboard` | Existing page stacked four KPI cards, three quick actions, repository cards, and two tables | Replace with compact totals, repository rows, next actions and recent records; preserve persisted data and links |
| p4 issue list | `/issues`, `/repositories/:repositoryId/issues` | Table and filters are present; controls and metadata density vary | Keep filtering/sync/pagination; establish one toolbar and readable list/table hierarchy |
| p5 issue detail | `/issues/:repositoryId/:issueNumber` | Detail and comments exist; target separates narrative from metadata and next action | Preserve GitHub content; move metadata to a supporting rail where width permits |
| p5 analysis | `/issues/:repositoryId/:issueNumber/analysis` | Analysis/history content exists; card repetition obscures evidence versus inference | Group issue evidence, AI findings, uncertainty, and history distinctly |
| p7–8 plan and task breakdown | `/issues/:repositoryId/:issueNumber/engineering-plan` | Plan summary, tasks, risk, approval are present but similarly weighted | Establish plan overview, ordered tasks, testing/rollback, and clear human decision region |
| p8 workflow and code change viewer | `/issues/:repositoryId/:issueNumber/workflow` | Timeline plus a long stack of agent cards; file changes are embedded | Keep Coordinator, task execution and persisted run selection; expose active stage and file navigation |
| p9–10 testing, review, docs and publication | workflow sections on same route | Functional post-change and publication panels exist; reference depicts separate conceptual screens | Keep truthful `not_run`, review and explicit final approval; no fabricated route or result |
| p11 reports, notifications, settings | `/reports`, `/notifications`, `/settings`, `/profile` | Persisted-data tables/cards exist with feature-specific controls | Use shared page heading/list/form rhythm; retain existing filters and actions |
| p12 repositories, detail, branches | `/repositories`, `/repositories/:repositoryId[/*]` | Three-column repository cards hid long names and made scanning slow | Replace list cards with full-width rows; retain detail tabs, branch data and configuration |
| p13 state and responsive examples | all implemented routes | Loading/error/retry components exist; mobile shell previously hid navigation | Keep one mobile drawer and truthful state labels; verify visually at mobile width |

## C. Route and screen inventory

Priority: P0 is the application shell and approval path; P1 is core navigation; P2 is supporting or public presentation. The routes below are from `frontend/src/app/App.tsx`.

| Actual route | Component / existing capability | Redesign and shared elements | Responsive need | Priority |
| --- | --- | --- | --- | --- |
| `/` | `LandingPage`; public entry or authenticated dashboard redirect | Clear hero, concise lifecycle, consistent CTA | Stack sections | P2 |
| `/login` | `LoginPage`; GitHub OAuth entry | Focused sign-in and permission explanation | Single column | P1 |
| `/auth/github/callback` | `GitHubCallbackPage`; validates callback and redirects | Consistent loading/error state | Readable at mobile width | P1 |
| `/onboarding/configuration` | `ConfigurationPage`; connected account | Shared step header and account panel | Wrap account metadata | P1 |
| `/onboarding/repository-access` | `RepositoryAccessPage`; select accessible repository | Shared search/list/form language | List and controls stack | P1 |
| `/onboarding/repository-permissions` | `PermissionsPage`; permission check | Consistent status and recovery | Wrap permission rows | P1 |
| `/onboarding/project-configuration` | `ProjectConfigurationPage`; validated branch/settings | Readable configuration form | Full-width fields | P1 |
| `/onboarding/ready` | `ReadyPage`; completion/navigation | Restrained confirmation | Stack content | P1 |
| `/dashboard` | `DashboardPage`; persisted counts, repositories, issues, runs | Reduce density, clear next actions | Single-column sections | P1 |
| `/repositories` | `RepositoriesPage`; authorized list, search, sync, pagination | List/card hierarchy and controls | Wrap filters and names | P1 |
| `/repositories/:repositoryId` | `RepositoryDetailsPage`; overview and metadata | Consistent heading/tabs | Metadata stacks | P1 |
| `/repositories/:repositoryId/branches` | `RepositoryDetailsPage`; branch list | Shared list/status treatment | Long names wrap | P1 |
| `/repositories/:repositoryId/settings` | `RepositoryDetailsPage`; validated normal settings | Shared form and save feedback | Inputs span width | P1 |
| `/repositories/:repositoryId/issues`, `/issues` | `IssuesListPage`; filters, sync, pagination | Accessible table/list toolbar | Horizontal table scroll | P1 |
| `/issues/:repositoryId/:issueNumber` | `IssueDetailPage`; issue, comments and links | Readable issue context and actions | Long titles wrap | P1 |
| `/issues/:repositoryId/:issueNumber/analysis` | `AIAnalysisPage`; analysis and history | Evidence versus inference hierarchy | One-column sections | P0 |
| `/issues/:repositoryId/:issueNumber/engineering-plan` | `EngineeringPlanPage`; plan, tasks, approval | Risk, evidence, tasks, separate plan gate | Task metadata stacks | P0 |
| `/issues/:repositoryId/:issueNumber/workflow` | `WorkflowPage`; execution, diff, post-change and publication | Timeline, diff, truthful testing, distinct publication gate | Timeline and diff scroll | P0 |
| `/engineering-plan` | `WorkflowsListPage`; workflow history/entry | Searchable run list and status | List scroll | P1 |
| `/reports` | `ReportsPage`; persisted workflow reports | Filter/readability consistency | Table scroll | P2 |
| `/notifications` | `NotificationsPage`; unread/read actions | Clear unread affordance | Item wrap | P2 |
| `/settings` | `SettingsPage`; account/repository settings | Form/panel consistency | One column | P2 |
| `/profile` | `ProfilePage`; authenticated account | Compact profile details | Stack details | P2 |

There is no independent code-change or publication route; both are sections of the workflow route. No Knowledge Base route exists. All protected screens share `AppLayout`; onboarding intentionally does not use that shell.

## D. Supported flows

GitHub OAuth and validated repository configuration lead through onboarding once; ordinary `/repositories` navigation remains separate. A synchronized issue links to analysis, then a generated engineering plan. The human plan decision gates workflow start. The workflow contains repository understanding, task coordination and coding proposals, followed by impact analysis, optional isolated testing, review, and documentation. A separate explicit `PUBLISH` confirmation binds the final approval before GitHub commit/branch/PR publication. Persisted run IDs appear in the workflow query string and in reports/history. Backend guards and data contracts stay authoritative.

## E. Redesign order

1. Shell, navigation and shared visual primitives; then dashboard.
2. Public/authentication and onboarding sequence.
3. Repositories, issues and analysis/plan presentation.
4. Workflow timeline, tasks, diff, post-change, documentation and publication controls.
5. Reports, notifications, profile and settings.
6. Build, lint, navigation and responsive browser checks; document remaining gaps.

The project vision and final requirements define the lifecycle and human gates. Architecture/flow PDFs and target screenshots informed navigation and visual hierarchy, while the current routes and API contracts above determine actual supported behavior.

## F. Day 10.2 implementation versus reference

The dashboard reference has a dense metric row and activity areas. The implemented redesign keeps the useful repository/activity destinations but replaces the large metric cards and decorative quick-action grid with compact totals, real repository rows, and two explicit next actions. The repository list likewise changes its JSX from a three-column card collection to a full-width row list. Login and the shared onboarding frame now provide a consistent progression without the unused “or” divider. Analysis and workflow separate evidence, inference, active execution state, file navigation, and human publication decisions more clearly. Reports and notifications have distinct summary/control regions. These are page-structure changes, not just palette overrides.

Protected route screenshots are still needed to compare spacing and hierarchy against p4–p12 in a real authenticated session. The public landing and login were inspected in a rendered local browser; the 390 px viewport override produced an actual browser inner width of 325 px, so its screenshot cannot be treated as a normal 390 px device capture. DOM width checks on that login view found no document overflow. Refer to [README.md](README.md) for evidence and the outstanding visual pass.
