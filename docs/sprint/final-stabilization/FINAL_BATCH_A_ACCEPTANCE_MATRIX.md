# Final Stabilization — Batch A Acceptance Matrix

Status meanings: **PASS** = executed evidence passed; **BLOCKED** = required
environment unavailable; **NOT RUN** = not executed and not represented as pass.

| Requirement | Status | Evidence / remaining action |
|---|---|---|
| Branch created from merged clean `develop` | PASS | `codex/final-stabilization-release` from `988ce44` |
| Suggestions begin at two characters | PASS | utility/unit contract and shared component source |
| Case-insensitive partial name/owner/full-name matching | PASS | 6 persisted repository tests plus 2 contract tests |
| Bounded authorized results | PASS | limit 8; existing account-scoped backend query |
| Suggestion click uses existing detail route | PASS | `/repositories/:id` shared callback contract |
| Arrow Up/Down, Enter and Escape | PASS | deterministic navigation test and ARIA/source contract |
| No duplicate debounce/request after submit | PASS | pending timer and request are cancelled before submit/select |
| Late response protection | PASS | request identity plus abort signal |
| Account-switch isolation | PASS | account-keyed reset, abort, and same-query re-evaluation |
| Explicit full search preserved | PASS | header and page submission still use `/repositories?search=` |
| Search focus border corrected | PASS | one token-derived focus ring in scoped shared CSS |
| Visibility/language custom dark menus preserved | PASS | existing custom `RepositoryFilterMenu` retained |
| Reports native dropdown dark hint | PASS | `color-scheme: dark`, dark options and restrained focus |
| Knowledge loading state | PASS | merged independent request lifecycle; frontend suite passes |
| Knowledge empty/error/timeout/retry states | PASS | Day 18 lifecycle contracts included in 192 passing tests |
| Knowledge private-policy restriction | PASS | persisted API tests and existing policy response retained |
| Reports persisted list/filter mapping | PASS | persisted application API suite |
| Report artifact ownership/versioning | PASS | persisted reporting/knowledge API suite |
| No report generation on navigation | PASS | read-only GET remains separate from explicit POST |
| Missing/stale/failed historical evidence truthful | PASS | persisted API behavior and existing UI contracts |
| Validation failure included in terminal metric | PASS | new focused service regression |
| Full frontend suite | PASS | 192 passed, 0 failed |
| Frontend production build | PASS | completed successfully |
| ESLint | PASS | completed successfully |
| Python compilation | PASS | completed successfully |
| Authenticated keyboard browser acceptance | BLOCKED | in-chat IAB cannot reach host Vite server |
| 1440 px browser check | NOT RUN | requires reachable authenticated browser fixture |
| 1024 px browser check | NOT RUN | requires reachable authenticated browser fixture |
| 768 px browser check | NOT RUN | requires reachable authenticated browser fixture |
| 390 px browser check | NOT RUN | requires reachable authenticated browser fixture |

Overall verdict: **PARTIAL ACCEPTANCE** because browser evidence is missing; there
are no known failing automated or persisted checks in the Batch A scope.
