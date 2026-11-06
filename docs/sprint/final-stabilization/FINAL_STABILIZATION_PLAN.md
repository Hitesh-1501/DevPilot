# DevPilot Final Stabilization Plan

## Working branch

All stabilization work remains on `codex/final-stabilization-release`, originally
based on reviewed `develop` commit `988ce44`. Batch C began from revision
`50eaca3`, after the reviewed Batch B offline-gate repair. No stabilization batch
performed a push, merge, release, or deployment.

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

## Batch C completed scope

1. Repository-wide source, test, migration, asset, script, and documentation
   inventory with conservative active/legacy/unused/uncertain classifications.
2. Removal of four unreachable starter/retired assets, six empty unused feature
   barrels, one obsolete execution marker, one empty root npm lockfile, and one
   ineffective nonstandard pytest configuration file.
3. Descriptive renaming of repository/issue, analysis/plan, and workflow
   stylesheets with production, test, and QA fixture imports updated.
4. Archival of the obsolete bootstrap completion claim with an explicit
   historical warning rather than deletion.
5. Consolidated documentation index plus corrected developer and API guides.
6. Full frontend, focused deterministic AI, focused persisted backend/API,
   compilation, OpenAPI construction, Alembic-head, and diff checks.

No application behavior, API contract, schema, dependency, approval gate, or
security boundary changed in Batch C. Ambiguous legacy modules, root test
scaffolding, smoke scripts, migrations, screenshots, and audit records were
retained.

## Remaining stabilization work

- Batch A and B authenticated multi-viewport/browser scenarios listed above
  remain separate acceptance work where not already covered by rendered fixtures.
- The root README remains intentionally minimal; the requested final GitHub README
  belongs to Batch E and was not created here.
- Do not begin Batch D, Batch E, release preparation, or broad cleanup without
  explicit user authorization.
