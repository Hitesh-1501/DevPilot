# Day 10 Section 05 — AI Analysis and Engineering Planning

Status: Section 05.1 correction implemented for review. Authenticated browser checks cover persisted success, historical/stale plans, the refined task timeline, and deterministic loading/provider-error fixtures. Day 10 is not complete.

## Section 05.1 correction

Reopening an existing plan no longer sends a generation request. The Analysis screen reads analysis and plan history, matches the selected analysis to its saved plan, and renders **View Engineering Plan** when one exists. The backend also treats ordinary generation as idempotent for an analysis: it locks the issue, returns the latest saved plan for that analysis, and never constructs an AI client. Only the explicit **Regenerate plan** action sends `regenerate=true` and appends a new version. Regenerating an approved plan requires confirmation, preserves the approved historical version, and produces a new plan that needs a fresh approval.

The Task Breakdown now uses a connected numbered timeline, clear task cards, recorded dependency text, AI-estimate labels, a neutral **Proposed** status, and a truthful execution notice. Approved snapshots say **Included in plan** and explicitly state that tasks have not been executed. Approval, code execution, and publication remain separate actions.

Plan file scope is saved with its exact plan version in the existing JSONB payloads. The structured planner contract now supports an optional `action` (`create`, `modify`, or `delete`) on a required-file candidate and optional per-task `proposed_files`. Historical rows without either field remain readable. The UI shows the saved path, rationale, optional recorded action, and **Not verified** state. When no candidate was recorded it says **File scope not yet determined**. It never infers an action from a filename.

AI-proposed paths remain suggestions. Path validation rejects traversal, absolute paths, protected directories, environment files, sensitive configuration, Windows device names, and malformed paths. Task breakdown only authorizes a missing file as a creation when the saved plan explicitly records `action: create`; all other candidates still require repository evidence. The Coding Agent continues to verify existence and content against the pinned repository revision before proposing a patch. Actual created/modified/deleted results belong to the later code-change viewer.

Development-only `?fixture=loading` and `?fixture=error` analysis states provide deterministic visual QA without a provider call. Their copy identifies them as fixtures, and Retry removes the fixture query and returns to persisted data.

See [the regeneration bug report](REGENERATION_BUG_FIX.md) for the failure path, corrected API behavior, and regression coverage.

## References and implementation

Inspected all seven approved images in `C:/Users/Asus/Documents/DevPilotAI_resouces/05_AI_Analysis_Planning/target_screens/`: `ai_analysis_screen.png`, `engineering_plan.png`, `task_breakdown.png`, `plan_review.png`, `plan_approve.png`, `ai_analysis_loading.png`, and `ai_analysis_error.png`. Also inspected `DESIGN_NOTES.md`, the current-design screenshots, existing API contracts, issue/plan services, and Section 01–04 reports. The targets are visual references; their illustrative task counts, confidence, filenames, and effort were not copied.

Changed `frontend/src/features/issues/pages/AIAnalysisPage.tsx`, `EngineeringPlanPage.tsx`, and added `frontend/src/features/issues/styles/section-05.css`. The Section 05.1 correction also extends existing planner/API schemas and services without adding a route, dependency, database column, or migration. New optional fields persist inside the existing plan JSONB columns.

The AI Analysis view now groups the synchronized issue body as reported evidence and the saved AI result as inference. It shows real severity, confidence labeled as AI self-assessment, possible cause, affected areas, recommendations, model, history, and timestamps. Its Generate button invokes the existing plan-generation POST once and navigates to the returned plan ID. The loading view uses skeletons and a running status without percentages; failed saved runs and request errors show a reason, retry, refresh, and issue navigation. Opening an existing result makes no AI call.

Engineering Plan uses URL-addressable Overview, Task Breakdown, Dependencies, Testing Strategy, Implementation Details, Review, and Approved views. All content comes from the saved plan. Tasks retain their recorded order, IDs, type, priority, complexity guidance, and dependencies. Historical missing fields are marked unavailable; proposed files are labeled AI candidates. Review displays tasks, testing, business impact, risk and rollback guidance. Approve/reject use the existing backend decision endpoints and then re-read plan history. Stale and historical decisions remain disabled. Approval does not start a workflow; the Approved screen has a separate Open AI Workflow action. See [routes and states](ROUTES_AND_STATES.md).

## Verification

| Check | Result |
| --- | --- |
| Plan API/service/repository regression | 33 passed against the guarded `devpilot_db_pytest_test` database; deterministic mocks, no live AI/GitHub writes |
| Planner contract, prompt and workflow scope | 31 passed; covers optional actions, task candidates, invalid references, no-candidate compatibility, and actionless create denial |
| Analysis API/service regression | 12 passed against the same test database; deterministic mocks |
| Workflow handoff/authorization regression | 5 passed, 17 deselected; approved-plan idempotency, unapproved rejection, authentication, ownership, and read/cancel paths against the guarded test database |
| Frontend TypeScript/Vite production build | Passed, 2,045 modules; existing >500 kB chunk advisory |
| Frontend ESLint | Passed |
| `git diff --check` | Passed |
| Authenticated browser | Real saved Issue #3 in `Hitesh-1501/CalculateAgeInMinutes`; reopening showed **View Engineering Plan**, selected the exact saved plan ID, and retained five historical versions without generation |
| Deterministic browser fixtures | Loading and provider-error layouts captured with `fixture=loading` and `fixture=error`; copy confirms no AI provider call, and Retry returned to the persisted analysis |
| Stale approval safety | Historical awaiting plan showed disabled Approve and Reject buttons after refresh |
| Responsive | Plan and Analysis inspected at 1440, 1280, 768, and 390 px; document `scrollWidth` equaled `clientWidth` at all four widths |

The browser used existing persisted development records read-only. It did **not** run live AI, create a plan, approve/reject a current plan, start a new workflow, or write to GitHub. The backend tests cover those mutations with mocks; they do not prove a live provider outcome. A current approved plan had one saved task and descriptive effort guidance; the target mockup's four tasks and numeric effort were deliberately not displayed.

## Actual browser captures

- [AI Analysis](visuals/ai-analysis-1440.png), [768 px](visuals/analysis-768.png), and [390 px](visuals/ai-analysis-390.png)
- [Engineering Plan](visuals/engineering-plan-1440.png), [768 px](visuals/plan-768.png), and [390 px](visuals/engineering-plan-390.png)
- [Task Breakdown](visuals/task-breakdown.png)
- [Plan Review with a historical awaiting plan and disabled decisions](visuals/plan-review-stale.png)
- [Plan Approved](visuals/plan-approved.png)

The screenshots show actual DevPilot API data after the final compacting of the plan summary strip. The default browser viewport is narrower than the target reference; dedicated 1440 px and 390 px captures are included.

## Remaining limitations

- Approve, reject, and regenerate button mutations were not exercised against development records because that would create or alter live saved data. Focused API/service tests passed, and the browser verified existing approved, awaiting, and stale states.
- The broad read-only AI directory includes a pre-existing async provider-timeout test that stalled under this machine's Python 3.13/pytest-asyncio environment. The 31 directly affected synchronous contract/workflow tests and all 33 guarded database tests passed; the stalled test is not reported as passing.
- Long titles, reduced-motion appearance, and keyboard focus traversal were not fully captured. CSS includes breakpoints and reduced-motion handling, but visual acceptance remains with the user.
- The shared Section 01 shell has a top “Analyze Issue” action and a smaller logo/header arrangement than the conceptual Section 05 images. This section did not alter the approved shared shell.

Ready for Section 05 visual review, with the two missing loading/error captures and live decision interaction called out. Do not begin Section 06 before approval.
