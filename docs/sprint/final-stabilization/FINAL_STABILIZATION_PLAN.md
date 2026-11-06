# DevPilot Final Stabilization Plan

## Working branch

All stabilization work remains on `codex/final-stabilization-release`, based on
the reviewed `develop` commit `988ce44`. No commit, push, merge, release, or
deployment has been performed.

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

## Future stabilization batches

Do not begin Batch B or release preparation without explicit user authorization.
When authorized, preserve this branch and the current scoped changes, review the
working tree first, and address only newly approved and reproduced defects.
