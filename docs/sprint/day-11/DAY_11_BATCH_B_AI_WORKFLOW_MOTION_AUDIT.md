# Day 11 Batch B — AI Workflow Motion Audit

## Scope and branch safety

- Read `C:/Users/Asus/Documents/DevPilotAI_resouces/day11_codex_prompt.txt` before implementation, together with the current Section 05/06 workflow implementation, Section 09 state/accessibility work, the Day 11 Batch A audit, and the approved workflow references.
- Continued on the existing `codex/day-11-batch-a` branch. No branch was created or switched.
- Preserved the existing dirty Batch A working tree. No reset, stash, commit, push, merge, publication, Gemini call, GitHub write, backend change, database change, or agent-orchestration change was made.
- Batch B changes are limited to AI Analysis, Engineering Plan, workflow planning/execution views, and Coding Agent feedback. Testing, Review, Documentation, and Publication Agent screens were not redesigned or changed.

## Outcome

Batch B adds a shared, accessible AI-working treatment and makes workflow motion follow real request state or persisted workflow state. It does not use timers to advance a stage, estimate progress, or upgrade saved results.

The automated acceptance result is **PASS**. Rendered browser and motion acceptance remains **pending** because an authenticated controllable browser was unavailable; no screenshot-based visual acceptance is claimed.

## Screen-by-screen changes

### AI Issue Analysis

Before:

- Initial loading used a small generic loading message rather than the eventual two-column workspace shape.
- The active request used a separate spinner panel with weaker hierarchy.
- Saved sections had no restrained arrival treatment.

After:

- Initial loading uses a layout-matched planning workspace skeleton.
- `Analyzing repository issue` appears only while the real request-backed `running` state is active.
- The fixture explanation remains explicit when deterministic fixture mode is used.
- Saved success/error/analysis sections receive a short opacity/translate reveal.
- Existing duplicate-request guards, cancellation behavior, saved history, and typed Section 09 error classification remain intact.

### Engineering Plan

Before:

- Initial loading was generic.
- Plan generation used a page-specific spinner row.

After:

- Initial loading uses the same layout-matched planning skeleton.
- Initial generation and regeneration use the shared `Preparing engineering plan` treatment with source-specific, truthful copy.
- Indeterminate progress is used because the provider supplies no percentage.
- Task rows and saved state panels use short restrained reveals only after actual data renders.
- Awaiting approval, approved, rejected, stale/versioned plans, validation errors, retry behavior, mutation locking, immutable bindings, and explicit human approval remain unchanged. Nothing auto-approves.

### Workflow execution timeline and overview

Before:

- Running and selected states were accurate but visually similar.
- Completed stages had no transition scoped to a newly persisted completion.
- Replaying a blanket entrance effect could incorrectly imply fresh execution.

After:

- The current persisted running stage receives a violet breathing mark and active-card emphasis.
- A completion confirmation runs only when the same mounted rail observes a non-completed persisted state transition to `completed`.
- Initial mount, refresh with already-completed stages, route/view selection, and historical navigation do not count as a new completion.
- The selected historical view remains a separate `Viewing` treatment and never drives execution motion.
- Connector confirmation is tied to the same genuine completion transition. There is no timer-based stage advancement.
- Persisted task rows, status chips, and counts use restrained transitions without inventing values.

### Repository Understanding

- A repository-working state is shown only when the persisted `repository_analysis` stage is `running` and no saved repository-understanding result exists.
- Existing saved evidence, verified/unverified status, pinned revision, empty-state, and failure information remain the source of truth.
- Saved file/path content is not animated.

### Task Breakdown and Coordinator

- Task Breakdown shows a working treatment only when the persisted task-breakdown stage is running and no tasks have yet been saved.
- Coordinator shows `Preparing eligible tasks` only while the persisted coordinator stage is running.
- Existing ready, dependency-waiting, blocked, executing, completed, failed, and cancelled classifications remain unchanged.
- Opening or selecting a task remains navigation only and cannot execute an agent.

### Coding Agent and saved proposal feedback

- The previous local spinner notice is replaced by the shared compact AI-working treatment.
- `Generating code proposal` includes the exact active task ID/title and appears only for the already-derived active execution state.
- Inspection tasks use `Preparing inspection findings` instead of falsely claiming code generation.
- The component explicitly states that no provider percentage or execution log is available.
- Saved result sections receive a short reveal only when the artifact is rendered.
- Existing scope diagnostics, provider/validation failures, retry actions, proposal navigation, authorized paths, and saved unified diffs are unchanged.
- No compile, test, push, or publication success is claimed.

## Exact workflow stage inventory inspected

The existing complete rail remains intact:

1. Overview
2. Repository Understanding
3. Task Breakdown
4. Coordinator Execution
5. Coding Agent
6. Code Changes
7. Impact Analysis
8. Testing Agent
9. Review Agent
10. Documentation Agent
11. Publication Agent

Batch B motion changes apply only through Code Changes. Downstream stages remain visible because they are part of the saved workflow architecture, but their Batch C screens were not modified.

## Timeline state mapping

| Persisted state | Presentation and motion |
| --- | --- |
| Completed | Existing semantic green treatment; a brief check/connector confirmation only on a newly observed persisted transition |
| Running/current | Violet active marker and gentle 2.5-second breathing glow |
| Pending/waiting | Muted existing treatment; no progress motion |
| Blocked | Existing amber treatment and saved reason; no progress motion |
| Failed | Existing red terminal treatment; no working animation |
| Cancelled | Existing terminal treatment; never receives completion motion |
| Available/not run | Existing truthful neutral treatment; no fabricated success |
| Historical view selected | Purple `Viewing` highlight only; does not alter or animate the actual current stage |

Skipped or not-run testing continues to use the existing truthful timeline result and is never upgraded to completed by this work.

## Shared visual system and assets

- `frontend/src/components/AIWorkingState.tsx` provides stage-specific headings, concise descriptions, optional detail, full/compact layouts, `role="status"`, `aria-live="polite"`, and `aria-busy="true"`.
- `frontend/src/styles/ai-working-state.css` provides the bounded navy/violet/cyan treatment, 2.6-second icon pulse, indeterminate progress accent, mobile sizing, and reduced-motion fallback.
- `frontend/src/features/issues/components/PlanningWorkspaceSkeleton.tsx` provides the Analysis/Plan layout-matched initial skeleton.
- No bitmap, generated, remote, or unused illustration asset was added. The working visual intentionally reuses local Lucide `BrainCircuit` and `Sparkles` icons with CSS styling.

## Accessibility and responsive behavior

- Processing regions use polite live status announcements and `aria-busy`.
- Decorative icons, sparkles, progress tracks, and skeleton geometry are hidden from assistive technology.
- The shared working treatment reserves its own height to avoid illustration layout shift.
- Mobile rules reduce the visual column and padding without horizontal overflow.
- Existing stage buttons, task buttons, focus styles, long-path wrapping, mobile rail behavior, and Activity History layout remain unchanged.
- Every new animation has a `prefers-reduced-motion: reduce` alternative. Reduced-motion mode removes breathing, connector/check confirmation, result/task entrances, and status transitions; indeterminate progress becomes a static subdued bar.

## Files modified for Batch B

New:

- `frontend/src/components/AIWorkingState.tsx`
- `frontend/src/styles/ai-working-state.css`
- `frontend/src/features/issues/components/PlanningWorkspaceSkeleton.tsx`
- `frontend/src/features/workflow/day11BatchB.test.mjs`
- `docs/sprint/day-11/DAY_11_BATCH_B_AI_WORKFLOW_MOTION_AUDIT.md`

Updated:

- `frontend/src/features/issues/components/PlanGenerationState.tsx`
- `frontend/src/features/issues/pages/AIAnalysisPage.tsx`
- `frontend/src/features/issues/pages/EngineeringPlanPage.tsx`
- `frontend/src/features/issues/styles/section-05.css`
- `frontend/src/features/workflow/components/WorkflowCoding.tsx`
- `frontend/src/features/workflow/components/WorkflowWorkspace.tsx`
- `frontend/src/features/workflow/styles/workflow-coding.css`
- `frontend/src/features/workflow/styles/workflow-workspace.css`
- `frontend/src/features/workflow/utils/workflowWorkspaceState.ts`
- `frontend/src/features/workflow/utils/workflowWorkspaceState.test.mjs`
- `frontend/src/features/workflow/utils/workflowRendering.test.mjs`

Other modified/untracked files shown by Git belong to preserved Day 11 Batch A work and were not discarded.

## Deterministic verification

All verification avoided live providers and repository writes.

| Check | Result |
| --- | --- |
| Focused Batch B workflow/analysis/plan tests | PASS after updating two stale copy expectations |
| Complete frontend Node test suite (`node --test`) | PASS — 129 tests, 0 failures |
| ESLint (`npm.cmd run lint`) | PASS |
| Production TypeScript/Vite build (`npm.cmd run build`) | PASS — 2,081 modules transformed |
| `git diff --check` | PASS |

The build retains the pre-existing Vite warning that some production chunks exceed 500 kB. This task did not add a dependency or change chunking.

Added/extended coverage proves:

- Analysis and plan working treatments depend on real pending flags.
- Approval pending and approved remain distinct and no effect auto-approves.
- Running timeline motion requires the persisted current running stage.
- Historical navigation is selection only.
- A completion effect is eligible only for a genuine non-completed to completed state transition.
- Persisted blocked, failed, and cancelled states do not receive running motion.
- Coding working feedback appears for a real request/persisted execution and not for an inactive saved run.
- All Batch B motion styles provide reduced-motion alternatives.

The server-render test bundler reports a harmless warning that the CSS import is ignored in the Node-only static markup bundle. The production Vite build includes the stylesheet normally and passes.

## Visual verification and remaining limitations

- Approved target screenshots and current production component structure informed the state hierarchy, timing, colors, and layout preservation.
- Automated static rendering, TypeScript build, and CSS/state assertions passed.
- Authenticated browser capture at 1440px, 1024px, and 390px was not available in this pass. No screenshots or recordings were fabricated, and pixel/motion acceptance remains pending.
- A future authenticated browser review should confirm the running pulse, one-time transition behavior during a real persisted status change, reduced-motion preference, and responsive appearance at the three required widths.
- Backend provider rate-limit/billing/timeout behavior was not invoked. The UI continues to rely on the already implemented typed Section 09 error classification and saved domain diagnostics.

## Final assessment

**Automated implementation: PASS**  
**Browser visual/motion acceptance: PENDING**  
**Overall Batch B: PARTIAL pending authenticated visual review**

Batch C was not started.
