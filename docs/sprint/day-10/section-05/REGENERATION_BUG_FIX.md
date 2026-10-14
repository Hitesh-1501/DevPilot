# Engineering Plan Regeneration Bug Fix

## Failure path

The Analysis page previously labeled its action as navigation, but the handler always called `POST /engineering-plan`. The backend treated every POST as regeneration and appended a new row. Returning to Analysis and clicking the plan action could therefore call Gemini again, create duplicate plan versions, and invalidate the expected approval journey.

## Corrected behavior

1. Analysis loads issue, analysis history, and plan history with GET requests.
2. If the selected analysis already has a plan, the action is **View Engineering Plan** and navigates to that exact saved plan ID.
3. If the latest completed analysis has no plan, the action is **Generate Engineering Plan**.
4. An ordinary generation POST is idempotent for an analysis. Under the existing issue lock, the service returns the saved plan before it constructs an AI client.
5. Only the explicit plan-page action sends `regenerate=true`.
6. Approved-plan regeneration has a confirmation dialog. The prior plan and approval remain in history; the new version starts at `awaiting_approval`.
7. Frontend in-flight refs and disabled controls prevent rapid double clicks from issuing duplicate mutations.

## Required-files contract

`review_details.required_files` already persisted safe AI-proposed paths in the plan's JSONB review payload. Section 05.1 adds a backward-compatible optional action and per-task references:

- `action`: optional `create`, `modify`, or `delete`; absent when intent is not supported.
- `proposed_files`: task-level paths that must also occur in the same plan's required-file list.

Historical plans need no migration because both fields default safely when absent. File paths remain unverified suggestions. Validation rejects unsafe paths and inconsistent task references. Repository analysis and the Coding Agent must still verify the pinned revision. An absent path becomes an authorized create candidate only when the approved plan explicitly recorded `action: create`.

## Regression evidence

- Repeated ordinary POSTs return the same plan ID, retain one history row, and call the deterministic LLM client once.
- Explicit regeneration returns a new ID, retains both history rows, and calls the deterministic client a second time.
- API read-back preserves proposed files and actions.
- Historical tasks without `proposed_files` deserialize with an empty list.
- Invalid/duplicate/unknown paths fail validation.
- Actionless missing candidates do not authorize file creation.
- Authenticated browser reopening displayed **View Engineering Plan** and navigated to the saved plan query ID.

No live Gemini call was used for this correction or its visual fixtures.
