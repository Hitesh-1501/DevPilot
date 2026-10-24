# Section 08 Batch 02 — Report Details Visual Fix Audit

## Scope

This pass redesigns only the Report Details screen. The existing route, authenticated workflow query, ownership checks, Reports List, workflow agents, publication safeguards, and saved evidence contracts remain unchanged.

The approved target inspected at original resolution was:

`C:/Users/Asus/Documents/DevPilotAI_resouces/08_Supporting_Screens/target_screens/report_detail.png`

The `current_design` folder does not currently contain a Report Details capture, so the before-state comparison used the actual Batch 02 production component and its CSS. No separate latest browser screenshot was attached to the correction request.

## Problems corrected

- Body and metadata text was commonly 8–10 px, making evidence difficult to scan.
- Progression omitted pending/not-run stages and compressed every visible stage into a narrow row.
- A missing or zero-length timestamp could appear as a measured zero-second duration.
- Activity used a narrow panel, showed only ten events, and ordered them newest first instead of presenting execution progression.
- Testing, proposal validation, and Review status were blended into one panel, allowing a Review provider failure to look related to test execution.
- Task rows used dense spacing and weak actions.
- Changed-file rows showed the entire path as one label instead of separating the file name and directory.
- Findings appeared as undifferentiated text sections rather than evidence grouped by source and meaning.
- The previous desktop row gave Progression, Distribution, and Activity competing narrow columns.

## Before and after structure

| Area | Before | Corrected structure |
| --- | --- | --- |
| Header | Small title and compressed controls | 34 px title, stronger icon block, readable breadcrumb, clear Back and Refresh actions |
| Run identity | Compact four-column strip with small metadata | Target-style identity surface with issue/repository, semantic saved status, real start time, and measured duration |
| Metrics | Correct values but small labels | Four balanced cards with readable labels, values, and concise provenance |
| Progression | Only stages with evidence; very small labels | Prominent horizontally scrollable stage rail showing every persisted stage and explicit state-only/timestamp evidence |
| Durations | Could show misleading zero seconds | Displays a duration only when two valid timestamps produce a positive measured interval |
| Distribution | Small donut and legend | 145 px donut, readable category legend, counts, and calculated percentage of saved tasks |
| Activity | Narrow, newest first, first ten only | Full-width chronological timeline, independently scrollable, all events retained, consecutive identical retries grouped with expandable timestamps |
| Tasks | Dense table | Larger typography, increased row spacing, explicit evidence/action labels, and mobile cards |
| Validation | One mixed evidence panel | Separate Actual Test Execution, Proposal Validation, and Review Agent Outcome panels |
| Files | Full path treated as one label | File name, directory, action, task, verification provenance, and prominent exact View Diff action |
| Findings | Flat repeated blocks | Semantic Impact Risk, Warnings, Recommended Verification, Review, Documentation, and Publication sections |

## State and data accuracy

- Stage ordering and state come from persisted `run.stages`.
- Timestamps and durations appear only when persisted timestamps support them.
- Skipped stages display **Not run**.
- Testing totals appear only when commands contain saved pass/fail/skip counts.
- A Testing Agent `not_run` result says no disposable runner execution was recorded and is not shown as success.
- Proposal validation reports saved proposal records and persisted proposal digests separately.
- Review provider failure is displayed only in the Review Agent panel and explicitly states that it does not change the Testing state.
- Review findings render only when a successful saved Review result exists.
- File operations use the saved `create`, `modify`, or `delete` action.
- Proposed files remain labeled as saved proposals, not GitHub commits.
- Missing Impact, Review, task, event, and optional publication evidence has a specific unavailable/empty state.

## Interaction audit

| Control | Result |
| --- | --- |
| Back to Reports | Uses the validated saved Reports URL and preserves available list filters |
| Refresh | Refetches the exact workflow run and eligible saved publication lifecycle; it does not run an agent |
| Open task breakdown | Opens the selected run with `view=tasks` |
| Inspect task / View evidence | Carries exact run and task IDs into Coding Agent or Code Changes |
| Open Testing Agent | Appears only when a Testing result exists and opens the saved Testing stage |
| Open code changes | Appears only when proposals exist |
| Open Review Agent | Appears for a saved Review result or saved Review failure |
| View diff | Carries exact run, task, and file path |
| Documentation / publication links | Appear only when corresponding saved evidence exists |
| Repeated attempts | Native expandable disclosure shows every preserved retry timestamp and message |

No action on this screen starts or retries an agent.

## Unsupported target features

- **Export Report** remains omitted because no supported export API exists.
- Synthetic trend comparisons such as “versus last seven days” remain omitted because the exact run contract does not store that evidence.
- Model names are not added to tasks unless the saved contract directly provides them.
- Target test-success counts are not reproduced when Testing is `Not run` or command totals are unavailable.

## Responsive behavior

- **Desktop:** progression and task distribution share a balanced top row; workflow activity spans the full width below them; validation evidence uses three distinct columns.
- **Tablet:** header/identity regions reflow, validation becomes two columns, and Review spans the row.
- **Mobile:** all panels stack; progression becomes a connected vertical timeline; activity becomes a compact vertical event list; task rows become labeled cards; file paths wrap inside their own panel.
- Horizontal scrolling is contained inside the desktop progression rail rather than creating page-level overflow.
- Long event messages, task descriptions, file names, and directories wrap within their content areas.
- Reduced-motion support remains in place for loading/refresh animation.

## Files changed in this correction

- `frontend/src/features/application/pages/ReportDetailsPage.tsx`
- `frontend/src/features/application/styles/application.css`
- `frontend/src/features/application/utils/reportDetailPresentation.ts`
- `frontend/src/features/application/utils/reportDetailPresentation.test.mjs`
- `docs/sprint/day-10/section-08/REPORT_DETAILS_VISUAL_FIX_AUDIT.md`

The Reports List was not changed during this correction.

## Verification

- `node --test src/features/application/utils/reportDetailPresentation.test.mjs`
  - **5 passed**.
  - Covers exact proposal counts/evidence, missing durations, chronological ordering, honest Not Run state, exact deep links, safe return targets, and retry grouping without loss of events.
- `npm.cmd run build`
  - **Passed** (`tsc -b` and Vite production build).
  - Vite emitted the existing informational large-chunk warning.
- `npm.cmd run lint`
  - **Passed** with no errors or warnings.
- No backend files changed, so backend tests were not rerun for this visual-only correction. The earlier Batch 02 ownership/read tests remain unchanged.
- `git diff --check`
  - **Passed**. Git emitted only existing line-ending conversion notices for frontend files.

## Visual acceptance

Source-level comparison confirms the corrected hierarchy and target-inspired proportions, but final visual acceptance remains **pending**. The available isolated browser does not have an authenticated DevPilot session and redirects protected report routes to `/login`, so real 1440 px, 1024 px, and 390 px authenticated screenshots could not be captured.

No Gemini requests, GitHub writes, workflow executions, commits, pushes, or deployments were performed.
