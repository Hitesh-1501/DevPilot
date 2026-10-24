# Section 09 / Batch A — Visual Consistency and Responsive Audit

Date: 2026-10-23  
Branch: `codex/day-10-ui-redesign`  
Assessment: **PARTIAL — source, state, responsive-rule and automated checks pass; current authenticated multi-viewport visual acceptance is pending.**

## Scope and evidence

This pass audited the implemented React application without changing backend contracts, routes, data, approvals, workflow behavior or persistence. The primary visual baseline was page 13 of `DevPilotAI_resouces/week plans/target screens.pdf`, which defines the expected loading, empty, success, failure, offline, timeout, authentication, permission, validation, processing, terminal, diff, responsive and motion language. Project vision, architecture, theme, visual, behavior and safety documents were also inspected. Application source and the latest Section 06–08 completion reports were treated as the implementation source of truth.

The current Codex browser cannot reach the local authenticated application. Earlier attempts against the same Vite host returned `ERR_CONNECTION_TIMED_OUT`, and no Chrome surface is exposed to this task. Consequently, no new screenshot is claimed and no build result is presented as visual proof. Desktop, tablet and mobile ratings below mean the source structure and explicit CSS breakpoint behavior were inspected; **VR pending** means rendered verification at that width remains required.

Legend: **Good** = coherent implementation with no source-level blocker; **Fair** = usable but has a consistency or readability concern; **Pending** = requires authenticated rendered review; **N/A** = the state does not apply to the screen.

## Screen audit matrix

| Screen | Desktop | Tablet | Mobile | UI states | Target match | Issues | Priority |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Landing (`/`) | Good; VR pending | Good; VR pending | Good; explicit 760/420px rules | Static content and navigation states present | Good direction | Large hero image assets increase first-load cost; current rendered comparison pending | P2 / Batch C |
| Login (`/login`) | Good; VR pending | Good; VR pending | Good; dedicated narrow layout | Connecting/disabled/live status present | Good | OAuth redirect has no explicit timeout recovery on this screen | P1 / Batch B |
| GitHub callback | Good | Good | Good | Loading and safe error/retry-to-login present | Good | Provider/network timeout is folded into the generic failure copy | P1 / Batch B |
| Onboarding: account configuration | Good; VR pending | Good | Good; cards stack | Loaded account, missing profile and navigation states present | Good | Several supporting labels remain below the 12px typography token | P2 / Batch C |
| Onboarding: repository access | Good; VR pending | Good | Good; controls and rows stack | Loading, API error, empty, filters and selection present | Good | No explicit offline state; generic API failure handles it | P1 / Batch B |
| Onboarding: permissions | Good; VR pending | Good | Good | Loading, granted, partial, failure and retry present | Good | Permission rows need rendered long-copy review | P2 / Batch C |
| Onboarding: project configuration | Good; VR pending | Good | Good; form becomes one column | Loading, validation, empty branches, save failure and disabled present | Good | Long branch names need real 390px validation | P2 / Batch C |
| Onboarding: ready | Good | Good | Good; actions stack | Success, redirect progress and destination actions present | Good | Redirect motion is reduced only through page-specific rules; verify countdown announcement | P2 / Batch C |
| Dashboard | Good; prior rendered evidence exists, current VR pending | Good; 2×2 metrics and collapsed grid | Good; stacked content | Loading, retry, zero-workspace, partial empty and populated states present | Good | Loading uses textual placeholders in content panels rather than the page-13 skeleton language | P2 / Batch C |
| Repositories list | Good; VR pending | Good; row grid contracts | Good; row content/actions stack | Loading, error/retry, no repositories, no search results and pagination present | Good | Long metadata and action density need current 390px comparison | P2 / Batch C |
| Repository overview | Good; VR pending | Good | Good | Loading, not found/error, empty issue activity and populated states present | Good | Recent issue rows lacked keyboard activation; fixed in this pass | Fixed |
| Repository branches | Good; VR pending | Good | Fair; wrapping rules exist | Loading, empty result/filter, protected/default states present | Good | Copy action does not expose a persisted success announcement | P2 / Batch B |
| Repository settings | Good; VR pending | Good | Good; sticky action region | Loading, request error/retry, validation, saving and saved notice present | Good | Sticky action bar needs rendered overlap review at 390px | P2 / Batch C |
| Issues list | Good; VR pending | Fair; table scrolls at 900px | Fair; 760px table remains horizontally scrollable | Loading, error/retry, empty/filter-empty, syncing and disabled states present | Fair to good | Table is usable through horizontal scroll but does not become a mobile card list; row keyboard activation fixed | P1 / Batch C |
| Issue details | Good; VR pending | Good | Good; responsive detail layout | Loading, API error/retry, issue state and comment-empty states present | Good | Supporting metadata still uses 11px text | P2 / Batch C |
| AI Analysis | Good; historical real capture exists | Good; two columns collapse | Good; signal cards stack | Loading, running, failed/retry, empty history and completed results present | Good | Explicit offline/timeout presentation is absent | P1 / Batch B |
| Engineering Plan | Good; historical real capture exists | Good; grids collapse | Good; controls and task metadata stack | Loading skeleton, timeout/failure/retry, missing plan, awaiting approval, rejected and approved present | Good | Dense review content still needs current visual acceptance | P1 / Batch C |
| AI Workflow list | Good; historical real capture exists | Good; compact responsive list | Good; mobile row layout exists | Loading, error/retry, empty/filter-empty and saved run statuses present | Good | Status badge fit and long repository names require current browser comparison | P1 / Batch C |
| Workflow start / no run | Good; historical evidence | Good | Good | Latest-approved eligibility, unapproved, stale plan, duplicate-safe pending and error states present | Good | None found at source level | P2 |
| Workflow overview | Good; historical evidence | Good; rail/content adapt | Good; single-column workspace | Persisted aggregate, cancelled/history and next-action states present | Good | Current authenticated geometry pending | P1 / Batch C |
| Repository Understanding | Good; historical evidence | Good | Good | Verified/unverified evidence, pinned revision, empty and historical states present | Good | None found at source level | P2 |
| Task Breakdown / task detail | Good; historical evidence | Good | Good | Ready, waiting, blocked, failed, completed, cancelled and missing evidence present | Good | Dense dependency metadata needs current 390px review | P2 / Batch C |
| Coordinator | Good; historical evidence | Good | Good | Correct ready/running/waiting/blocked/failed/completed counts present | Good | None found at source level | P2 |
| Coding Agent | Good; historical evidence | Good | Good | Ready, executing, proposal saved, inspection review, blocked, failed, retry and cancelled present | Good | Long path and diagnostic selection need current mobile interaction review | P1 / Batch C |
| Code Changes | Good; historical evidence | Good | Good; file navigation scrolls | Empty, saved proposal versions and task-specific selection present | Good | None found at source level | P2 |
| Unified Diff | Good; historical desktop/tablet/mobile fixtures | Good | Good; internal horizontal scroll | Create/modify/delete, no patch, invalid task/file and provenance states present | Good | Real long-line touch scrolling should be rechecked | P1 / Batch C |
| Impact Analysis | Good; historical evidence | Good | Good | Ready, running, completed, failed/retry and missing evidence present | Good | Zero relationship evidence is clear, but high-density evidence lists need current review | P2 / Batch C |
| Testing Agent | Good; historical evidence | Good | Good | Not run, running, completed, failed and evidence-unavailable states present | Good | None found at source level; `not_run` remains truthful | P2 |
| Review Agent | Good; historical evidence | Good | Good | Pending, running, completed, saved failure and explicit retry present | Good | None found at source level | P2 |
| Documentation Agent | Good; historical evidence | Good | Good | Pending, blocked, completed and saved preview states present | Good | None found at source level | P2 |
| Publication Agent | Good; historical evidence | Good | Good | Not ready, approval required, confirmation, publishing, uncertain reconciliation, failed and published states present | Good | Destructive approval controls require current keyboard/focus review | P0 / Batch C |
| Workflow completed / failed | Good; historical evidence | Good | Good | Coding-complete, published-complete, cancelled-history and actionable failure states are distinct | Good | None found at source level | P2 |
| Activity History | Good; historical evidence | Good | Good; independent scroll and stacking | Zero, one, many, long message, failed retry history and newest-first states covered | Good | Current browser must confirm panel height and scroll at all widths | P1 / Batch C |
| Reports list | Good; VR pending | Good; 2-column metrics and 1-column charts | Good; table becomes labelled row cards | Loading skeleton, error/retry, empty/filter-empty and populated states present | Good | Many labels are 9–11px, below the shared 12px minimum token | P1 / Batch C |
| Report details | Good; VR pending | Good; panels collapse | Good; evidence rows stack | Invalid link, loading, 403, 404, retry, unavailable evidence and populated states present | Good | Dense evidence and filenames need current rendered review | P1 / Batch C |
| Notifications | Good; VR pending | Good; feed/filter layout adapts | Good; stacked feed and controls | Loading skeleton, API error/retry, zero, filter-empty, marking, pagination and populated states present | Good | Several labels/badges are 7–10px and should be raised | P1 / Batch C |
| Settings | Good; VR pending | Good; cards collapse | Good; one-column controls | Loading, request failure/retry, repository-empty/filter-empty, feedback, disabled/unavailable provider states present | Good | Supporting labels and badges use 8–10px text; tab keyboard semantics do not implement arrow navigation | P1 / Batch C |
| Profile | Good; VR pending | Good; charts collapse | Good; responsive chart rules present | Loading skeleton, full error/retry, partial provider errors, empty, unavailable and populated states present | Good | Charts and long values need current 768/390px visual acceptance; small labels recur | P1 / Batch C |
| Shared application shell | Good; sidebar matches latest approved direction | Good; 76px icon rail at 1100px | Good; 720px drawer and scrim | Auth profile fallback, notification count and active route states present | Good | Mobile drawer focuses the first item but does not trap focus; profile menu lacks Escape/arrow-key handling | P1 / Batch C |

## Cross-screen findings

### Visual system

- The shell, current sidebar, dashboard, repositories, issues, workflow and Section 08 surfaces consistently use the established navy background, indigo/violet AI accents and semantic status colors.
- Shared tokens exist, but feature CSS still contains many hard-coded near-equivalent colors, radii and font sizes. `application.css` is especially broad and contains Reports, Report Details, Notifications, Settings and Profile styling in one large file. Consolidation should be a Batch C refactor only if it can preserve current behavior.
- The most visible typography inconsistency is supporting text below the declared `--text-xs` 12px token. Reports, Notifications and Settings contain multiple 7–11px labels, badges and timestamps. This is readable only at generous desktop scaling and should be corrected with rendered comparison.
- Existing tables and code surfaces generally constrain long data using wrapping, ellipsis or local scrolling. The Issues list intentionally retains a 760px table at narrow widths, so mobile users must horizontally pan; other Section 08 tables convert into labelled cards.

### Responsive behavior

- The shared shell changes from a 260px sidebar to a 76px icon rail at 1100px, then to a 272px drawer below 720px. Feature layouts provide breakpoints from 1180px down to 420px.
- Workflow preserves a three-column desktop workspace, collapses supporting columns for tablet and uses a single-column layout with horizontally scrollable stage/file navigation for smaller screens.
- Report, notification, profile, dashboard and repository grids explicitly collapse at tablet and phone widths. No source-level fixed page width was found that should force document-wide horizontal overflow; wide issue tables and diffs use intentional local scrolling.
- The requested 1440px, 1024px, 768px and 390px acceptance remains pending because current rendered access is unavailable.

### State coverage for Batch B

The application has strong domain states: loading, skeletons, empty, API error/retry, validation, disabled mutations, running, completed, failed, cancelled, blocked, not-run testing, uncertain publication and permission errors. The remaining shared gaps are:

1. No shared offline detector or dedicated offline state is implemented.
2. Axios has a 15-second timeout, but screens generally map it to a generic request failure rather than a distinct connection-timeout state.
3. Session expiry is safely refreshed or redirected to login, but there is no preserved “session expired” explanation after redirect.
4. Permission-denied presentation is specialized on Report Details and converted to safe messages elsewhere; it is not a shared component.
5. Some copy-to-clipboard and background refresh actions have no consistent success announcement.

These are Batch B state-system tasks. They should not be solved by inventing backend states or replacing feature-specific evidence.

### Accessibility and motion

- The shell provides a skip link, semantic navigation labels, mobile drawer focus entry, Escape-to-close for the drawer and visible focus styling.
- This pass added keyboard activation and visible focus to the two remaining pointer-only saved-record rows: the Issues table and repository recent-issue list.
- The mobile drawer does not trap focus, and the account menu lacks Escape and arrow-key menu behavior. Settings tabs expose tab roles but do not implement arrow-key movement.
- Reduced-motion rules exist for the shell and several major animated screens, but 28 CSS files declare motion while only 15 contain a local reduced-motion rule. Repository, code-change and several legacy/shared animation rules therefore rely on partial rather than comprehensive motion reduction.

## Low-risk corrections made in Batch A

1. `IssuesListPage.tsx`: issue rows are now keyboard focusable and activate with Enter or Space; the nested Analyze button has an explicit button type and keeps its separate action.
2. `RepositoryDetailsPage.tsx`: recent issue rows are now keyboard focusable and activate with Enter or Space.
3. `issues-list.css` and `section-04-target.css`: both row types now have an explicit visible focus treatment using the existing violet token.

No other UI was redesigned. Existing routes, API contracts, workflow IDs, approval gates, publication safeguards and prior Section 08 sidebar work were preserved.

## Verification

| Check | Result |
| --- | --- |
| Frontend presentation/state tests (`node --test` over 11 `*.test.mjs` files) | **PASS — 100 tests** |
| Frontend production build | **PASS — 2,072 modules** |
| ESLint | **PASS** |
| Vite bundle observation | Build passed; existing advisory remains for the 731.77kB JS chunk. Large public PNG assets are 1.19–1.51MB each. |
| Authenticated 1440/1024/768/390 screenshots | **PENDING — no browser connected to the local authenticated app** |
| `git diff --check` | Recorded after the audit document and final source review |

The frontend has no package-level `test` script; the repository’s actual deterministic frontend tests are Node test files and were run directly. No backend tests were needed because this pass made no backend change.

## Recommended next work

### Batch B — behavior and state completion

1. Add one shared network-state classification for offline and timeout failures, without replacing specific authorization or domain errors.
2. Preserve a safe session-expired reason through the redirect to Login.
3. Standardize permission-denied and successful clipboard/background-action announcements.
4. Add focused tests for the new shared state mapping and assistive announcements.

### Batch C — visual correction and responsive acceptance

1. Capture the real authenticated application at 1440px, 1024px, 768px and 390px for every protected route and workflow stage; fix only defects visible in those captures.
2. Raise essential Section 08 labels, timestamps and badges to at least the 12px token where space permits.
3. Decide whether Issues should become labelled cards below 700px instead of retaining a 760px scrolling table.
4. Complete reduced-motion coverage for repositories, code-change, onboarding-ready and shared legacy animation styles.
5. Add focus trapping to the mobile drawer and complete keyboard behavior for the profile menu and Settings tabs.
6. Split the oversized application stylesheet only after visual acceptance, preserving selector order and current data behavior.

## Remaining limitations

- This is not pixel-perfect acceptance. Current authenticated screenshots could not be captured.
- Historical real screenshots and deterministic fixture screenshots were used only to understand earlier accepted behavior; they are not presented as evidence of the current build.
- Visual geometry, touch scrolling, browser zoom, high-contrast behavior and real assistive-technology output remain to be checked in a browser that can access the authenticated local application.
- The current large-bundle advisory and large public raster assets affect performance but do not fail the production build.

