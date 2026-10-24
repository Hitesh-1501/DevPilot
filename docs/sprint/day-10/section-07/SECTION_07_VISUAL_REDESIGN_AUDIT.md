# Section 07 Visual Redesign Audit

## Scope

This audit started with **Batch A** and now also records the focused correction requested after reviewing the authenticated workflow screenshots:

1. AI Workflow list
2. Impact Analysis
3. Shared execution timeline and Activity History
4. Testing, Review and Documentation saved-result screens
5. Failed downstream-agent recovery

Publication behavior remains separately human-approved and was not weakened by this correction.

## Reference comparison

### AI Workflow list

- Current reference: `07_Post_Coding_Publication/current_design/AI_workflow_screen.png`
- Target reference: `07_Post_Coding_Publication/target_screens/ai_workflow_screen.png`

Problems in the old screen:

- Every run was a wide plain row with weak hierarchy.
- Task progress was presented as a count without a visual progress indicator.
- Current stage and saved run identity were not visible.
- There was no search, status filtering or sorting.
- The previous correction left the workspace too narrow and visually removed from the target, while the toolbar and run rows blended into the page background.
- Mobile rows did not reorganize technical metadata into a readable card.

Implemented structure:

- Replaced the plain list with a wide, scan-friendly saved-run workspace that uses the available content area beside the application sidebar.
- Added four compact target-aligned summary cards. Their values are derived from saved run/task states only: active, coding complete, needs attention and cancelled. No publication state is inferred.
- Strengthened the page header, human-control context card, filter controls, column labels and individual run-card borders to restore the target screen's panel hierarchy.
- Added an issue/run identity group, repository, task progress, persisted current stage, last-updated time, status and navigation affordance.
- Added a progress bar derived only from persisted completed tasks and total tasks.
- Added local search across issue, repository and current stage.
- Added truthful filters for all, active, coding completed, attention and cancelled states.
- Added last-updated/oldest sorting using persisted `updated_at` values.
- Described completed workflow runs as coding proposals saved; the list does not claim publication without lifecycle data.
- Added a two-column summary layout for tablet widths and a one-column summary plus compact run-card composition at 640px and below.

### Impact Analysis

- Current reference: `07_Post_Coding_Publication/current_design/impact_analysis_screen.png`
- Target reference: `07_Post_Coding_Publication/target_screens/impact_analysis_screen.png`

Problems in the old screen:

- The pending state consisted of one generic action card and left most of the workspace empty.
- A completed result was rendered as a single long prose section.
- Affected paths, repository relationships, dependency evidence, risk and regression advice were visually mixed together.
- The completed state had no explicit, safe handoff to Testing Agent.
- Historical results with missing fields were difficult to distinguish from complete analysis.

Implemented structure:

- Added a stage-purpose panel explaining the real saved-proposal boundary.
- Redesigned the ready state with three explicit execution guarantees: validated proposals, no repository write and persisted results.
- Added a dedicated completed-result workspace with:
  - impact summary based on recorded relationships, modules and evidence paths;
  - semantic risk treatment using the persisted risk level and rationale;
  - affected-file evidence showing the changed path, component, relationship and repository evidence path;
  - regression recommendations;
  - dependency changes and evidence provenance;
  - warnings and honest empty states for historical records;
  - a downstream handoff that opens Testing Agent without executing it.
- Kept the existing three-column workflow layout, execution rail and Activity History.
- Added one-column tablet/mobile behavior, long-path wrapping and full-width mobile handoff actions.

## Data and interaction integrity

- No impact counts are invented. Summary numbers are lengths of saved `affected_components`, `modified_modules` and unique evidence paths.
- Risk, compatibility, recommendations, dependency changes, file relationships and warnings come from the persisted `PostChangeResult` contract.
- Opening Impact Analysis or Testing Agent does not run an agent.
- The allowlisted-test checkbox remains explicit and downstream execution still uses the existing mutation and safety controls.
- No publication approval or GitHub behavior was changed.

## Authenticated screenshot correction

The supplied screenshots showed that Impact Analysis had completed and saved its result. The red failure belonged to Review Agent, which then correctly blocked Documentation Agent. Treating that state as an Impact Analysis failure would have contradicted the persisted workflow evidence.

The following corrections were made:

- The Overview stage is now displayed as a completed saved-run step.
- Code Changes is displayed as completed when persisted proposals exist. It no longer looks pending merely because the user is viewing another stage.
- Selected and current stages have separate visual treatments. Selecting historical results does not change the backend-derived current stage.
- Completed timeline connectors, stage markers and cards use a stronger green hierarchy; failed and blocked connectors remain distinct.
- Activity History summary values are full-width rows. The old first-item span rule no longer leaves an empty half-column after `Tasks completed`.
- Activity events remain newest-first and independently scrollable, with improved connectors, wrapping and status markers.
- Testing Agent now presents the saved execution status, environment, command evidence and recommendations without displaying an unrelated Review failure as its result.
- Review Agent now has an evidence-linked findings layout, severity treatment, maintainability assessment and saved provenance.
- Documentation Agent now presents the saved PR title, description and changelog in a publication-preview layout and retains the separate human-approval boundary.
- A failed Review or Documentation stage now offers an explicit retry. The retry resumes from validated saved Impact/Testing results and does not append duplicate events for stages that were not rerun.

### Review failure follow-up

The model note from this visual pass is superseded by
`SECTION_07_POST_CHANGE_AGENT_REPAIR.md`. Provider documentation reviewed during
the execution repair confirms that `gemini-2.0-flash` is retired; DevPilot now
uses the supported `gemini-3.6-flash` model. The backend must be restarted before
a running process observes the environment change.

No live provider request was made during either pass. Credentials, quota and
external provider availability therefore remain unverified, while deterministic
retry and persisted-state behavior are covered by the repair tests.

## Files changed in Batch A

- `frontend/src/features/workflow/pages/WorkflowsListPage.tsx`
- `frontend/src/features/workflow/pages/WorkflowPage.tsx`
- `frontend/src/features/workflow/components/PostChangePanel.tsx`
- `frontend/src/features/workflow/styles/workflow-workspace.css`
- `frontend/src/features/workflow/components/WorkflowWorkspace.tsx`
- `frontend/src/features/workflow/utils/workflowWorkspaceState.ts`
- `frontend/src/features/workflow/utils/workflowWorkspaceState.test.mjs`
- `frontend/src/features/workflow/utils/workflowRendering.test.mjs`
- `backend/app/core/config.py`
- `backend/app/services/workflow_service.py`
- `backend/app/tests/api/test_workflows_api.py`
- `docs/sprint/day-10/section-07/SECTION_07_VISUAL_REDESIGN_AUDIT.md`

The checkout also contains the previously completed Section 07 publication-stage integration files. They were not expanded into Batch B–D work here.

## Verification

- `npm.cmd run build` — **PASS**. TypeScript and Vite production build completed. Vite reported its existing large-chunk advisory.
- `npm.cmd run lint` — **PASS**.
- `git diff --check` — **PASS**. Git reported line-ending conversion notices only.
- Focused frontend state/rendering tests — **PASS, 56/56** using Node's built-in test runner.
- Backend syntax compilation for the changed service/configuration and Review Agent — **PASS**.
- Effective backend setting check — **PASS**, `settings.GEMINI_MODEL` resolves to `gemini-3.6-flash` without printing environment secrets.
- Backend retry and persistence results are recorded in the subsequent post-change agent repair report.

## Visual evidence

Target files inspected at original resolution:

- `C:/Users/Asus/Documents/DevPilotAI_resouces/07_Post_Coding_Publication/target_screens/ai_workflow_screen.png`
- `C:/Users/Asus/Documents/DevPilotAI_resouces/07_Post_Coding_Publication/target_screens/impact_analysis_screen.png`

Old UI files inspected:

- `C:/Users/Asus/Documents/DevPilotAI_resouces/07_Post_Coding_Publication/current_design/AI_workflow_screen.png`
- `C:/Users/Asus/Documents/DevPilotAI_resouces/07_Post_Coding_Publication/current_design/impact_analysis_screen.png`

Real authenticated 1440px and 390px captures are **pending**. The available local browser redirected `http://localhost:5173/ai-workflow` to `/login`; no authenticated session or deterministic authenticated browser fixture was available. Authentication was not bypassed, and no fake screenshot was generated. Build success is not treated as visual acceptance.

The user-provided rendered screen `codex-clipboard-8e343051-40b4-4022-9809-fa5377363f17.png` was also compared directly. It exposed the narrow centered layout, missing summary-card structure, weak row separation and distracting header curve corrected in this follow-up.

## Remaining Batch A review gap

The structural redesign and responsive implementation are complete, but final after-change visual acceptance still requires opening these real authenticated screens at 1440px and 390px. The available browser session redirects to login, so authenticated after-captures could not be produced. The user-supplied screenshots were used as the real before-state evidence; build success is not presented as visual acceptance.
