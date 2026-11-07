# Final Stabilization Batch E1 Browser Acceptance Matrix

## Browser environment result

The Codex in-chat browser could not reach the host development server. Vite was
started successfully on loopback and on all interfaces, but browser navigation
to both the loopback URL and the LAN URL produced
`ERR_CONNECTION_TIMED_OUT`. The production-component workflow QA fixture was
therefore also unreachable.

No screenshot is attached because the only rendered result was the browser's
network error page, not DevPilot. Build output and source tests are deliberately
not counted as browser acceptance.

## Viewport matrix

| Scenario | 1440 px | 1024 px | 768 px | 390 px | Notes |
|---|---|---|---|---|---|
| Login/OAuth/onboarding | BLOCKED | BLOCKED | BLOCKED | BLOCKED | Requires reachable browser and safe authenticated fixture |
| Shell/sidebar/header | BLOCKED | BLOCKED | BLOCKED | BLOCKED | Drawer and account-menu contracts pass automated tests only |
| Dashboard | BLOCKED | BLOCKED | BLOCKED | BLOCKED | No rendered overflow comparison available |
| Repository suggestions | BLOCKED | BLOCKED | BLOCKED | BLOCKED | Two-character, keyboard and stale-response contracts pass |
| Repository detail/issues | BLOCKED | BLOCKED | BLOCKED | BLOCKED | Mobile cards and internal table scroll pass source contracts |
| Analysis/engineering plan | BLOCKED | BLOCKED | BLOCKED | BLOCKED | Must not invoke a live provider during acceptance |
| Workflow rail/tasks/diffs | BLOCKED | BLOCKED | BLOCKED | BLOCKED | Safe fixture could not be reached |
| Publication approval | BLOCKED | BLOCKED | BLOCKED | BLOCKED | Must use mocked responses and never publish |
| Reports/details | BLOCKED | BLOCKED | BLOCKED | BLOCKED | Persisted fixtures required |
| Knowledge empty/data/error/timeout | BLOCKED | BLOCKED | BLOCKED | BLOCKED | All state contracts pass automated tests |
| Profile/settings/notifications | BLOCKED | BLOCKED | BLOCKED | BLOCKED | Keyboard and responsive contracts pass automated tests |
| Offline/reconnecting/session expiry | BLOCKED | BLOCKED | BLOCKED | BLOCKED | Physical browser/network evidence pending |

## Required local acceptance procedure

1. Start the deterministic backend against an isolated `_test` PostgreSQL
   database and isolated Redis. Do not use development or production data.
2. Start the frontend and sign in with the approved local fixture account.
3. Keep browser developer tools open and confirm no page visit starts AI,
   repository synchronization, workflow execution, report generation or
   publication.
4. At each viewport, verify:
   - no page-level horizontal overflow;
   - readable long repository names, filenames, task descriptions and patches;
   - visible focus and keyboard order;
   - dark search/dropdown hover, selected and focus states;
   - internal scrolling for tables, activity history and diffs;
   - loading, empty, error, timeout, disabled, blocked, failed and cancelled
     states;
   - reduced-motion behavior.
5. Use deterministic failures for Knowledge Base and reports; do not create fake
   persisted success evidence.
6. Use mocked publication responses and stop before any remote GitHub write.
7. Save sanitized screenshots for 1440, 1024, 768 and 390 px with the route,
   state and fixture identity recorded.

## Acceptance rule

Every entry remains **BLOCKED** until the real rendered DevPilot UI is observed.
Automated tests, source inspection and the production build establish regression
confidence but do not satisfy visual acceptance.

