# DevPilot Final Stabilization Plan

## Working branch

All stabilization work remains on `codex/final-stabilization-release`, originally
based on reviewed `develop` commit `988ce44`. Batch B began from the existing
Batch A revision `f01f747`. This Batch B pass performed no commit, push, merge,
release, or deployment.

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

## Future stabilization batches

Do not begin Batch C or release preparation without explicit user authorization.
When authorized, preserve this branch and the current scoped changes, review the
working tree first, and address only newly approved and reproduced defects.
