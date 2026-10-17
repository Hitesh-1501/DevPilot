# Section 6 Final Fix 01: Plan Regeneration and Workflow Binding

## Scope

This correction fixes plan regeneration feedback and binds workflow launch to the exact approved plan version chosen by the user. It does not redesign other pages, publish changes, start a real workflow, or call Gemini or GitHub.

## Root cause

The backend already accepted an explicit `plan_id`, rejected stale plans, scoped open-run reuse to that plan, and locked workflow creation against duplicate starts. The frontend dropped the plan identity when navigating from an approved plan to AI Workflow. The workflow page then selected the newest existing run and a cached latest-plan query, which could make an older run appear to have been silently reused.

The regeneration page also rendered its loading experience only when no saved plan was visible. Regenerating over an existing plan therefore left the old plan on screen without clear progress feedback.

## Changes

- The approved-plan action now carries the selected plan ID in the workflow URL and explicitly requests the start screen.
- Workflow launch loads persisted plan history and resolves the exact requested plan. Start is enabled only when that plan is the current completed approved version for the same issue.
- Historical, missing, stale, and unapproved plans remain visible where available but cannot start a workflow.
- Successful regeneration inserts and selects the returned saved version immediately, invalidates related queries, and explains that the new plan requires approval.
- Regeneration displays a full skeleton over existing content, disables repeated actions, and provides saved-plan-aware failure, retry, and timeout handling.
- Deterministic development fixtures cover loading, provider failure, and timeout rendering without consuming AI credits.
- Regression coverage proves that approved V2 creates a V2-bound run with V2's task snapshot while the V1 run and task snapshot remain unchanged. It also proves that V2 cannot start before approval, stale V1 cannot start after V2 becomes current, and repeated V2 requests reuse only the same open V2 run.

## Contract and persistence checks

- Frontend launch URL: exact `plan` plus `start=1`.
- Start request: explicit plan ID and request ID.
- Backend validation: issue ownership, current plan identity, completed generation, and approval.
- Persistence: workflow run stores the selected plan ID and immutable copied task snapshot.
- Duplicate protection: database lock plus plan-scoped open-run reuse.
- History: V1 run ID, plan ID, issue ID, and task snapshot remain unchanged after V2 starts.

No production backend schema, migration, dependency, or API contract change was required.

## Verification

- Frontend workflow utility tests: **52 passed**.
- Workflow API regression and concurrent-start tests: **2 passed, 40 deselected**.
- Engineering-plan regeneration and approval API tests: **5 passed, 9 deselected**.
- Frontend lint: passed.
- Frontend production build: passed. Vite retained the existing warning for a JavaScript chunk above 500 kB.
- `git diff --check`: passed; Git reported only existing LF-to-CRLF working-copy notices.

Browser verification used an authenticated saved issue and plan without performing mutations:

- The approved-plan action opened `/workflow?plan=<exact-plan-id>&start=1` and rendered the matching four-task plan before any start action.
- A historical cancelled V1 run remained read-only with its original two tasks and saved events.
- Deterministic loading and timeout fixtures verified disabled controls, skeleton feedback, recovery copy, and saved-plan visibility without provider calls.

## Evidence

- `screenshots/final-fix-01-plan-binding-after.png`
- `screenshots/final-fix-01-regeneration-loading.png`
- `screenshots/final-fix-01-regeneration-timeout.png`

The working tree already contained Section 06 Task 5 and Task 5A changes. Those changes were preserved and were not reset, committed, or pushed.
