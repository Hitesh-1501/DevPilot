# Task 05 — Coding Agent and unified diff final refinement

Date: 2026-10-17. Branch: `codex/day-10-ui-redesign`.

Implemented a focused refinement of Task 04. No commits, pushes, merges, deployments, live AI calls, generated-code execution, workflow mutations in the authenticated app, or GitHub writes were performed. No dependencies, migrations, persisted status enums or approval gates changed.

## Inspection and target comparison

Reviewed the Task 01–04 reports, production workflow components, state helpers, theme/CSS, diff parser, deterministic QA entry, Coding Agent prompt/context/acceptance validation, workflow API mappings and integration fixtures. The Day 1 sprint instructions remain applicable.

Actual references in `C:/Users/Asus/Documents/DevPilotAI_resouces/06_Workflow_Coding/target_screens/`:

- `coding_agent_execution.png`, `code_changes.png`, `code_diff_viewer.png`
- `Ai_workflow_overview.png`, `coordinator_execution.png`, `workflow_task_breakdown.png`
- `workflow_completed.png`, `workflow_failed.png`

| Area | Before | Task 05 result |
| --- | --- | --- |
| Coding hierarchy | Tall task/scope/outcome stack before execution or saved result | Compact cards; action/result and actual diagnostic precede scope; specific saved objective retained |
| Coding state | Legacy inspection recovery simultaneously appeared blocked and executable | Explicit ready-for-inspection recovery explanation; separate findings review; missing completed artifacts disclosed |
| Changes overview | Six large summary tiles, no file search/action filter | Single compact desktop summary row; searchable primary file list; action filter; unique paths versus task versions remain explicit |
| Diff composition | Narrow file sidebar competed with already narrow center; repeated explanatory boxes | Compact hero and rationale disclosure; 200px file sidebar in wide centers; file browser/review row above full-width code in narrower centers |
| Timeline | Tall rows; cancelled overview looked like failed execution; blocked events looked pending | Shorter connected rail, overview remains navigation, amber blocked/cancelled markers; selected historical view distinct from actual current view |
| History | Time only, no structured task reference | Compact dated events, persisted task IDs when available, newest sequence first without mutating saved order |

This follows the targets' dark panels, violet focus/current-stage accents, semantic states and three-column composition. It is not a pixel-identical reproduction: actual task text, available evidence and record state determine content. At 1440px the fixture columns measured 220 / 606 / 260px, with the center widest. The before image was captured at the browser's initial 1280px viewport; final desktop images use 1440px.

## Coding and state correctness

- Saved code proposals cannot be regenerated from the UI even when an old record retains a ready/pending status. The proposal remains inspectable; raw completed/prepared totals are not rewritten to invent successful completion.
- Task-specific code changes and a direct unified-diff action retain run/task/file identity. The diff can return to its originating task.
- Dependency waits, clarification/review blocks, actively executing tasks and failed tasks have separate counters. A failed task remains counted as failed even if an older proposal exists. Terminal runs have no executable-now count.
- Existing inspection-only preparation and explicit findings review remain separate from coding. The legacy `NON_CODE_TASK_UNSUPPORTED` inspection repair now has an honest recovery label instead of contradicting its available action.
- A generic expected outcome is described as lacking specific saved acceptance checks. A completed record without either proposal or findings explicitly discloses the absent artifact.
- Blocked diagnostics use amber; failures use red. Cancelled runs remain inspectable without execution actions.
- Human plan approval, pinned repository evidence, ownership, dependency/scope validation, publication approval and controlled test-execution protections remain enforced by the existing backend.

## Files, patches and history

- Search proposed files by path or task ID; filter Create/Modify/Delete. Empty filter results are explicit. Task-scoped views retain the all-run-proposals recovery action.
- Line totals include structurally valid saved patches only. Unique file paths and saved task versions are distinct, and totals are not advertised as a combined final commit.
- Historical proposals without recorded patch validation display a provenance warning in the list and viewer. Existing records are not retroactively marked verified.
- Preserved Task 04 parser/structural checks for old/new numbering, actual removals, additions, unchanged context, multiple hunks, `/dev/null`, missing final newlines and source text starting `---`/`+++` inside hunks. No fabricated rename or removed lines.
- Long lines retain whitespace and scroll within the code region; source highlighting remains safe React text rendering.
- Copy patch copies the literal saved patch. A read-only Raw patch disclosure supplies an exact manual-copy fallback, rather than asking the user to copy numbered/highlighted rendered rows.
- Activity API adds only optional `task_id`, restricted to IDs in this run; raw event data is not exposed. Old events remain compatible and no migration is required. Persisted sequence and timestamps remain unchanged.
- Desktop history retains independent scroll; mobile history remains collapsible. Empty/error/loading behavior continues through the existing run-query boundary and component empty states.

## Acceptance validator audit

Found and fixed a false rejection: removing every whitespace character before comparison erased changes inside string values and Python block indentation. The initial changed-file check now preserves exact content, then uses the existing token/AST comparison to reject functional comment/format-only changes. Explicit documentation whitespace-only rejection remains intact.

Added deterministic Kotlin, XML, TypeScript and Python string-whitespace cases, a Python indentation case and a documentation-whitespace rejection. Existing comment/docstring/import-only rejection, quoted requirement evidence, missing baseline, scope/protected path, structured syntax and generated-test-success-claim guards still pass.

These are substantive-change lower bounds, not proof that a proposal implements its requirements. Lightweight non-Python tokenization and AI explanations cannot establish behavioral correctness. Human review and isolated tests remain necessary; live model quality is unverified. No provider credits were used for visual examples.

## Task 01–04 limitation matrix

| # | Limitation | Status and evidence |
| --- | --- | --- |
| 1 | Duplicate starts | Already fixed and verified: concurrent start/API regression coverage passes; no live start performed |
| 2 | Saved-run restoration | Already fixed and verified: real selected diff and cancelled run survive refresh; fixture URLs retain identity |
| 3 | Approved plan reuse/no repeated Gemini | Already fixed and verified in mocked API suite; real exact saved-plan navigation inspected without regeneration |
| 4 | Dependency eligibility | Already fixed and verified, plus Task 05 UI saved-artifact guard and explicit dependency-wait label |
| 5 | Coordinator/counts | Fixed during Task 05: pending tasks no longer all counted as dependency waits; separate blocked/running/failed/eligible counters |
| 6 | Coding pending/completed mismatch | Fixed during Task 05 UI refinement; existing backend aggregate normalization/API read-back tests still pass; old records are not rewritten |
| 7 | Inspection-only tasks | Already fixed and verified by deterministic API review/unlock tests; Task 05 clarifies legacy recovery in the real app |
| 8 | Clarification recovery | Fixed during Task 05 presentation; revised approved plan remains required for genuine missing requirements; successful live recovery still unverified |
| 9 | Verified vs proposed scope | Already fixed and verified: renderer and API ownership/scope tests; no suggested path treated as edit authority |
| 10 | Filler rejection | Fixed during Task 05 false-positive correction; existing comment/format/import/docstring-only rejections remain covered |
| 11 | Kotlin/XML/TS/Python acceptance | Partially supported: deterministic structured/content acceptance verified for all four; live AI quality and runtime compilation unverified |
| 12 | Original/new lines | Already fixed and verified: parser tests and real persisted multi-hunk Kotlin diff show actual removals and new lines |
| 13 | Create/modify/delete | Already fixed and verified: deterministic renderer, patch/API persisted read-back; no new live repository modifications |
| 14 | Failed/cancelled/retry | Already fixed and verified in API/state tests; blocked and cancelled UI improved; real cancelled run and fixture retry presentation inspected without mutations |
| 15 | History integrity | Fixed during Task 05: optional task refs persist through API read-back; date display, semantic blocks and descending display sequence tested; stored order untouched |
| 16 | Stage/task navigation | Fixed during Task 05: diff-to-originating-task added; real return-current, task breakdown, saved plan and reload checked; fixture back/forward verified |
| 17 | Responsive layout | Fixed during Task 05 and browser-checked at 1440/1024/390; code scroll is internal; focus and mobile history verified |
| 18 | Live Gemini/runtime verification | Still unverified: no live AI, generated-code compilation/runtime, Docker execution or GitHub publication performed; separate controlled integration task recommended |

## Verification results

| Check | Actual result |
| --- | --- |
| Frontend workflow parser/state/renderer suite | 46 passed |
| AI suite, excluding database conftest | 213 passed; 4 optional Docker tests skipped |
| Workflow + publication API suites | 52 passed on guarded dedicated PostgreSQL test database and separate Redis database; mocked AI/GitHub |
| Frontend build/type check | Passed; existing >500kB minified JS chunk warning remains |
| Frontend ESLint | Passed |
| QA TypeScript configuration | Passed |
| Git diff whitespace check | Passed |

Commands from repository root (frontend commands from `frontend`):

```text
node --experimental-strip-types --test src/features/workflow/utils/*.test.mjs
npm.cmd run build
npm.cmd run lint
node node_modules/typescript/bin/tsc -p qa/tsconfig.json --noEmit
PYTHONPATH=<repository>;<repository>/backend
.venv/Scripts/python.exe -m pytest backend/app/tests/ai --confcutdir=backend/app/tests/ai -q
.venv/Scripts/python.exe -m pytest backend/app/tests/api/test_workflows_api.py backend/app/tests/api/test_publication_api.py -q
git diff --check
```

The root virtual environment was used because the backend virtual environment's pytest entry point is broken. The sandbox AI process stalled during startup and was terminated; the approved outside-sandbox run passed. An initial API command referenced the wrong publication filename and collected no tests; the corrected selected suites passed. An intermediate lint failure from the new test's Node global was corrected. Existing Pydantic ForwardRef deprecation warnings remain. No checks were weakened.

## Actual browser evidence

Authenticated app, read-only:

- CalculateAgeInMinutes issue #4, saved run `b9ccedc4-3a9f-4acc-8e92-850dbc44e7a6`: one saved T1 proposal, next T2 inspection-recovery state; both remain intact after navigation/reload.
- T1 historical patch displays +17/-2, two hunks and the missing-final-newline notice. Its old proposal includes KDoc/import changes and has no recorded validation provenance. It is displayed as historical, not endorsed as an accepted modern UI implementation. Task 05 does not rewrite it.
- Code changes → exact file diff → originating task; return to current T2, task breakdown and the exact saved plan URL all inspected without starting agents.
- CalculateAgeInMinutes issue #3, cancelled run `0da60279-7821-4654-a652-9de8f0854d46`: cancellation survives refresh, no Run Coding Agent button.
- Event task references visible after reload from the updated API.

Deterministic production-component QA harness:

- Coding, changes and diff checked at 1440 / 1024 / 390px. No page-level overflow. Tablet/mobile page widths were 1014/380px with a 10px scrollbar; the long-line diff's scroll width was 3669px inside its 667/340px container.
- Search/action filter and no-match recovery verified; 4 unique paths / 5 saved versions verified; invalid path patch has no substituted code and copy disabled; stale explicit file selection shows recovery.
- Clipboard read-back returned the exact saved Kotlin patch including headers, indentation, removed variable, replacement lines and trailing newline. Raw patch is read-only and selectable.
- Originating task, back/forward, file selection and mobile history expansion verified. Keyboard Tab reached the file button with a solid focus outline.
- Blocked fixture offers plan repair without Run; failed fixture offers Retry; buttons were not used to run live agents.
- Existing reduced-motion stylesheet rule was inspected; OS/browser reduced-motion emulation was not performed.
- Fixtures have no API/provider calls and execution buttons only display an explicit fixture notice. They do not prove live AI/runtime behavior. Browser viewport override was reset afterward.

### Screenshots — real authenticated application

![Real coding proposal](screenshots/task-05-coding-real-desktop.jpg)
![Real code changes](screenshots/task-05-changes-real.jpg)
![Real historical unified diff](screenshots/task-05-diff-real.jpg)

Initial baseline: `screenshots/task-05-before-coding-real.jpg`.

### Screenshots — deterministic fixtures

![Fixture coding desktop](screenshots/task-05-coding-fixture-desktop.jpg)
![Fixture changes desktop](screenshots/task-05-changes-fixture-desktop.jpg)
![Fixture diff desktop](screenshots/task-05-diff-fixture-desktop.jpg)
![Fixture diff tablet](screenshots/task-05-diff-fixture-tablet.jpg)
![Fixture diff mobile](screenshots/task-05-diff-fixture-mobile.jpg)

Additional mobile coding/changes evidence: `task-05-coding-fixture-mobile.jpg`, `task-05-changes-fixture-mobile.jpg` in the same screenshots folder.

## Changed source files

- `ai/agents/coding_agent/acceptance.py`
- `backend/app/api/v1/workflows.py`, `backend/app/schemas/workflow.py`
- `backend/app/tests/ai/workflow/test_coding_acceptance.py`, `backend/app/tests/api/test_workflows_api.py`
- `frontend/src/features/workflow/api/workflowApi.ts`
- `frontend/src/features/workflow/components/WorkflowCoding.tsx`, `WorkflowCodeReview.tsx`, `WorkflowWorkspace.tsx`
- `frontend/src/features/workflow/pages/WorkflowPage.tsx`
- `frontend/src/features/workflow/styles/workflow-coding.css`, `workflow-workspace.css`
- `frontend/src/features/workflow/utils/workflowWorkspaceState.ts`, `workflowWorkspaceState.test.mjs`, `workflowRendering.test.mjs`
- `frontend/qa/workflow-task4.tsx`, `workflowFixtures.ts`, `README.md`
- This report and labelled Task 05 screenshots.

## Remaining boundary and next task

The focused UI changes and deterministic/API checks are complete. Task 05 is not fully verified end-to-end with a live model. The recommended next task is a separately authorized controlled integration run against a small approved task: inspect pinned source, generate one proposal, review its real diff, and run applicable allowlisted tests in approved isolation. Keep publication separately approved. Existing historical proposals need independent review before use; saved completion alone does not establish implementation correctness.
