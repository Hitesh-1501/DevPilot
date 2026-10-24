# Workflow Task 4 fixtures

Run the existing Vite development server in `frontend` with `npm.cmd run dev`.
Open `/qa/workflow-task4.html?view=coding` or
`/qa/workflow-task4.html?view=diff&task=T2` on its reported localhost port.
Fix 04 repository/task checks use `/qa/workflow-task4.html?view=repository`,
`?view=tasks`, and `?view=coding&task=T3`. The repository fixture includes a
pinned revision, content-read evidence and explicitly labelled saved AI findings.

This development-only HTML entry imports the production workflow components.
The default production build still uses the normal application entry. Fixture
navigation is local browser history; no API, authentication, Gemini, GitHub,
branch, test-execution or publication operations occur. Execution/review buttons
display an explicit fixture notice instead of mutating a real workflow.

Supported `scenario` values are `ready`, `running`, `failed`, `blocked`,
`cancelled`, `inspection`, `unverified`, `historical`, `downstream` and
`downstream-failed`. Use `task=T1` for the
inspection scenario. `view` supports overview, repository, coordinator, tasks,
coding, changes, diff, impact, testing, review and documentation. The fixture preserves `runId=fixture-run`, task and file
selection in query parameters during navigation and reload.

Type-check fixtures and imported source with
`node node_modules/typescript/bin/tsc -p qa/tsconfig.json --noEmit` from frontend.
Render/state tests use the same deterministic data:
`node --experimental-strip-types --test src/features/workflow/utils/*.test.mjs`.

Fixture observations are not evidence of live AI generation or real repository
execution. The four saved file proposals include real create/modify/delete diff
structures solely for browser and renderer verification.

Task 05 also uses this harness. `scenario=versions` includes two task versions of
one path, `invalid` has a mismatched patch path, and `long` contains long lines,
multiple hunks and a missing-final-newline notice. Explicit unknown task/file
selectors show recovery instead of falling back to another saved proposal.
