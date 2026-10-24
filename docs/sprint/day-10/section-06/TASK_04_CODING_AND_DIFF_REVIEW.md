# Section 06 Task 4 — Coding Agent and patch review

16 October 2026 · `codex/day-10-ui-redesign`. Existing application architecture,
approval gates and publication protections are preserved. No dependency,
migration, commit, push, merge or deployment was introduced.

## Changes and Task 2–3 corrections

Coding Agent now uses a focused task header, saved objective/acceptance context,
dependency/priority/complexity metadata, independently labelled file scope,
execution/recovery controls, saved inspection findings or code proposal, and
navigation to the exact task's changes. It retains Task 3's three-column workspace
and saved activity history. Active execution has an indeterminate indicator;
there are no invented provider logs, elapsed times or percentages. Terminal run
state overrides transient execution state.

An unverified candidate previously received a Repository verified badge whenever
it was not a create path. That false badge is fixed. Unverified scope disables
implementation; saved authorization and backend verification remain separate.
Blocked/non-retryable tasks offer saved-plan review/revision. Retry uses existing
eligibility checks; request errors retain shared API/session/network/timeout
messages and a saved-run refresh action. An immediate frontend mutation lock
complements the backend's existing atomic claim.

Task labels are shared across Overview, Coordinator queue and Task Breakdown:
Proposal saved, Findings reviewed, Findings await review, Failed, and
Clarification / repair required. Aggregate tasks prepared counts still follow the
persisted completed enum. Coding separately reports saved code proposals and
reviewed inspections, preventing an inspection from being described as completed
implementation. Diff inspection selects Code Changes while preserving the
distinct backend-derived current stage.

Task/file/run IDs remain in existing query parameters. View this task's code
changes filters to that task; All run proposals removes the filter. File selection
retains its owning task. Unknown saved task/file selections show a recovery error
instead of silently opening another task's file. Navigation and refresh do not
execute agents. View Plan retains the saved plan ID.

## Coding behavior and safeguards

The existing inspection artifact already supports persisted findings, pinned
revision, provenance and explicit human review before dependency unlocking. This
task reuses that contract; observations remain saved AI inference, not verified
behavior. Clarification continues to use a persisted blocking diagnostic rather
than invented observations or file changes.

Conservative dispatch now recognizes Prepare design specifications and Document
implementation requirements as clarification. A documentation task naming a
README/Markdown file remains supported. The existing approved plan is not
rewritten. API regressions verify blocking persistence, rejected execution and no
Coding Agent provider call for these tasks.

Acceptance rejects comment/formatting-only source edits in every changed source
file of a functional proposal. A valid source edit can no longer conceal a second
filler-only source file. Documentation tasks retain their explicit exception.
New deterministic TypeScript/XML tests complement Kotlin/Python guards. Prompt
guidance now names XML resource references, TypeScript contracts and Python
service/async conventions, without allowing unsupported dependencies/frameworks.

These are conservative lower bounds, not semantic proof of relevance or
correctness. Requirement evidence remains an AI assessment; human review and
controlled tests are still required. Bounded fetched context, ownership, current
plan approval, pinned revision, protected paths and patch validation are unchanged.

## Code Changes and unified diff

The file overview reports unique paths, saved file versions, create/modify/delete
versions and patch additions/removals. Multiple tasks may propose the same path;
these are explicitly version totals, not a fabricated combined final commit.
Missing/inconsistent patches are excluded from line totals and visibly identified.

The viewer includes searchable file selection, file-type icons, original/proposed
paths, hunk headers, context, separate old/new line numbers, green additions, red
removals, horizontal source scrolling, copy feedback and lightweight escaped
source highlighting. Patch validation, human review and test provenance are
shown independently. Unknown historical provenance is labelled Not recorded.
Renaming is not supported by the current structured action enum and is not
invented by the UI.

A parser defect treating source lines starting `--- ` or `+++ ` inside a hunk as
headers is fixed. A display-level structural check verifies paths, action,
hunk counts and create/delete baselines before totals/copy/rendering. It does not
replace backend validation or establish trusted provenance. New create patches
use `--- /dev/null`; legacy zero-original `a/path` create patches remain readable.
Git apply round-trip tests verify create, modify, delete, multiple hunks and
missing-final-newline patches against disposable files without executing contents.

## Verification

| Check | Result |
| --- | --- |
| Frontend workflow parser/state/component-rendering tests | **38 passed** |
| Isolated deterministic AI suite | **207 passed, 4 skipped** |
| Workflow and publication API suites | **52 passed** |
| Frontend production build and lint | **Passed**; existing >500 KB chunk advisory |
| QA fixture TypeScript check | **Passed** |
| `git diff --check` | **Passed**; LF/CRLF notices only |

Commands: `node --experimental-strip-types --test src/features/workflow/utils/*.test.mjs`,
`npm.cmd run build`, `npm.cmd run lint`, and
`node node_modules/typescript/bin/tsc -p qa/tsconfig.json --noEmit` in frontend.
Backend checks used `.venv/Scripts/python.exe -m pytest` with root/backend
PYTHONPATH: `backend/app/tests/ai --confcutdir=backend/app/tests/ai -q` and
`backend/app/tests/api/test_workflows_api.py backend/app/tests/api/test_publication_api.py -q`.
The root environment was used because the backend-specific environment lacks a
working pytest entry. Sandbox PostgreSQL access was denied and the isolated AI
run stalled; approved outside-sandbox runs completed. API fixtures used guarded
`devpilot_db_pytest_test` and isolated test Redis. Four Docker runner cases require
`RUN_DOCKER_RUNNER_TESTS=1` and the approved image; they were not executed. Existing
Pydantic deprecation warnings remain. Final executed suites have no failures.

## Browser evidence and limits

Browser access worked in this task, resolving Task 3's browser connection blocker
for fixture inspection. `/qa/workflow-task4.html` imports production components
with explicitly labelled deterministic data and no API/AI/GitHub operations. It
is a separate development HTML entry, not a production application/auth route.
Execution/review buttons show a fixture-only notice; API execution is tested
separately. See `frontend/qa/README.md` for reproduction.

Checked 1440px desktop, 1024px tablet and 390px mobile. Document scroll widths were
1430, 1014 and 380–390px respectively; none exceeded viewport width. Real browser
inspection caught and corrected a squeezed mobile diff header. File search,
old/new line numbers, additions/removals, mobile expandable history, internal
desktop history scrolling, keyboard focus, and run/task/file-preserving
back/forward/refresh were exercised. Running, failed/retryable, cancelled,
clarification and inspection-review scenarios were checked in the browser.

Copy reached Copied after the browser clipboard write resolved. The browser-tool
clipboard read-back returned empty, so an independent exact clipboard read-back
is not claimed. Application code copies the saved patch directly, never the
highlighted HTML. No live Gemini generation, Android/Kotlin compilation, execution
of generated application code, authenticated live workflow mutation or GitHub
publication was performed. Fixture screenshots are not proof of those operations.

![Coding Agent — deterministic desktop fixture](screenshots/task-04-coding-desktop.jpg)

![Unified diff — deterministic desktop fixture](screenshots/task-04-diff-desktop.jpg)

Additional captures: [Code Changes](screenshots/task-04-changes-desktop.jpg),
[mobile Coding Agent](screenshots/task-04-coding-mobile.jpg),
[tablet diff](screenshots/task-04-diff-tablet.jpg),
[mobile diff](screenshots/task-04-diff-mobile.jpg).

## Changed files

- AI: `ai/agents/coding_agent/acceptance.py`, `main.py`; `ai/prompts/coding_agent.py`.
- Frontend: `components/WorkflowCoding.tsx` (new), `WorkflowCodeReview.tsx`,
  `WorkflowWorkspace.tsx`; `pages/WorkflowPage.tsx`; `styles/workflow-coding.css`
  (new); `utils/workflowWorkspaceState.ts`, `unifiedDiff.ts`, their tests and
  `workflowRendering.test.mjs`, all under `frontend/src/features/workflow/`.
- Backend tests: `backend/app/tests/ai/workflow/test_coding_acceptance.py`,
  `test_coding_agent_contracts.py`, `test_task_execution_methods.py`;
  `backend/app/tests/api/test_workflows_api.py`.
- QA: `frontend/qa/workflow-task4.html`, `workflow-task4.tsx`,
  `workflowFixtures.ts`, `tsconfig.json`, `README.md`.
- This report and six `screenshots/task-04-*.jpg` captures.

Stop point: Task 4 is implemented and ready for review. No later section started.
