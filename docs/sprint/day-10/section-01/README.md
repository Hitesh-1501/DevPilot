# Day 10 · Section 01 — Application shell and Dashboard

Status: **implementation complete; post-fix screenshot review pending**. This section is not accepted yet, and Day 10 is not complete.

## Visual references and decisions

The reference folder is `C:\Users\Asus\Documents\DevPilotAI_resouces\01_App_Shell_Dashboard`. I read `DESIGN_NOTES.md` and visually inspected `current_design/sidebar_header.png`, `current_design/dashboard_desktop.png`, `current_design/dashboard_desktop_1.png`, and `target_screens/dashboard_target.png`. [VISUAL_COMPARISON.md](VISUAL_COMPARISON.md) records the element-by-element comparison made before implementation.

The target's wider navy sidebar, clear active navigation, broad header search, direct Dashboard heading, compact summary cards, and repository/activity panels guided the new composition. The target also shows weekly changes, stars, AI-analysis totals, cross-product search, and an event stream. The current Dashboard API does not supply those fields, so the implementation uses only persisted repository, issue, and workflow records. The header search remains explicitly repository-only.

## Implementation

| Area | Change |
| --- | --- |
| `AppSidebar.tsx` | Rebuilt the nav hierarchy with real route selection, brand descriptor, and signed-in account footer. Existing route URLs and mobile drawer behavior remain. |
| `AppHeader.tsx` | Kept working repository search, notification count, profile menu, and logout. Added a working Settings shortcut and richer account identity. The shared Analyze Issue action remains accessible on mobile. |
| `AppLayout.tsx` | Retained protected shell behavior, skip link, route-close drawer, and Escape dismissal; opening the mobile drawer now focuses its first link, and Escape restores focus to the menu button. |
| `DashboardPage.tsx` | Replaced the previous content arrangement with a direct heading and issue action, four real totals, connected repository rows, recent persisted workflows, recent issues, and next actions. Workflow links carry the exact run ID. Loading, empty, unavailable, error, and retry states remain explicit. |
| Styles | Reworked `dashboard-shell.css` and `dashboard.css` around existing theme tokens and responsive breakpoints. Removed superseded shell rules from `product-ui.css` instead of layering contradictory overrides. Desktop uses a broad two-column layout; tablet/mobile stack panels and preserve repository metadata and issue timestamps. |

The frontend API contract, backend, authentication, repository configuration, issue/workflow authorization, and persistence were not changed. No sample repositories, metrics, activity, or AI results were added.

## Verification

| Check | Result |
| --- | --- |
| Frontend production build | Passed: `npm run build` (TypeScript and Vite, 2,040 modules). |
| ESLint | Passed: `npm run lint`. |
| Frontend tests | No test script is defined in `frontend/package.json`. |
| Diff hygiene | `git diff --check` passed. |
| Local route smoke | Vite served the app and `/dashboard` redirected an unauthenticated in-app browser session to `/login`, as expected. Local backend `/docs` returned HTTP 200. |
| Authenticated Dashboard screenshots | Reviewed two user-provided desktop captures of the real persisted Dashboard. They confirmed working data, navigation, statuses, account controls, and links. The review found an overly narrow centered canvas, excess sidebar spacing, a large grid-created blank area, and workflow rows that were too tall. These were corrected. A fresh post-fix capture is still needed. |

Build and lint show the source compiles cleanly; they do not prove the protected Dashboard's rendered layout or live API journey. No GitHub write operation was performed.

## Remaining visual differences and review

The target's unsupported trend badges, star counts, AI totals, and generic event feed are intentionally absent. “Recent workflows” shows saved runs rather than pretending to be a general activity feed. Screenshot review prompted a full-width content canvas, independent left/right panel stacks, compact workflow rows, a supported four-item Quick Actions grid, and tighter brand/navigation spacing. No mobile target image was supplied; the 390 px treatment is derived from the existing design rules and still needs a real screenshot review. The broad target search was constrained to the application's supported repository search.

To finish visual acceptance, refresh the authenticated app and capture the corrected Dashboard at roughly 1440 px desktop and 390 px mobile. Check header/sidebar proportions, card and row density, long repository/issue names, no horizontal overflow, drawer and profile controls, and error/empty states. Supply those screenshots because the Codex in-app browser does not share the authenticated Chrome session. Adjust any remaining visible discrepancies, then seek approval before Section 02. There is no product decision required unless the desired target content requires new API-backed data.
