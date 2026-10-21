# Section 07 — Post-Change Agent Repair

Date: 21 October 2026  
Scope: saved proposals → Impact Analysis → Testing → Review → Documentation → Publication readiness

## Outcome

The downstream workflow now preserves deterministic evidence across retries,
classifies Gemini failures without exposing provider response bodies, and resumes
from the failed Review or Documentation stage. The configured model is
`gemini-3.6-flash`. Google lists that model as stable, while the previously used
`gemini-2.0-flash` model was shut down on 1 June 2026.

No live Gemini call, GitHub write, publication, commit, push or deployment was
performed during this repair.

## Root causes

### Review Agent

1. DevPilot had been configured to call `gemini-2.0-flash`. The provider has
   retired that model, so saved Review attempts could fail before producing a
   structured result.
2. All provider failures were reduced to a generic message. A missing model,
   invalid key, exhausted quota, invalid structured request and transient service
   outage were indistinguishable in the persisted result and UI.
3. Every HTTP 400 response triggered a second JSON-mode request. That behavior was
   only appropriate for a schema rejection and could duplicate a permanent bad
   request.
4. A downstream retry recomputed and appended events for deterministic Impact and
   Testing stages even when those saved results remained valid.

### Impact Analysis

Changed proposal paths and repository relationship paths were compared as raw
strings. Equivalent paths such as `./app/src/...` and `app\\src\\...` therefore
failed to match. The result also exposed relationship evidence without separately
recording the validated files that actually changed. A zero relationship count is
still a valid repository-backed outcome; it now no longer hides the changed-file
evidence.

### Testing Agent

This deployment has `TEST_RUNNER_ENABLED=false`. The existing isolated runner is
an explicit Docker-based capability with allowlisted Python validation. It does
not provide an approved Kotlin/Android runner. The correct saved state for the
shown Kotlin proposal is therefore **Not run**, with zero executed commands. No
generated command was run on the host.

### Documentation and Publication

Documentation was correctly blocked by failed Review, but retrying the downstream
flow did not resume cleanly from saved evidence. Publication safeguards were
already present: a completed downstream result, saved documentation draft,
proposal digest binding, human review, separate approval and explicit publication
confirmation are required.

## Changes

### Provider and retry handling

- Updated Gemini defaults and the example/local runtime configuration to
  `gemini-3.6-flash`.
- Added safe provider classifications for unavailable model, authentication,
  quota, rate limit, invalid request, timeout, transport failure and temporary
  service failure.
- Added one bounded retry for transient service/transport failures only.
- Limited JSON-mode schema fallback to an actual 400 `INVALID_ARGUMENT` response
  that identifies a schema problem.
- Persisted `error_code`, `error_retryable`, provider HTTP status and failed stage
  with the saved post-change result. Raw provider messages and credentials are not
  persisted or returned.

### Saved-stage recovery

- Review retries reuse saved Impact and Testing evidence.
- Documentation retries also reuse the completed saved Review result.
- Previous failed events remain in Activity History while current stage status is
  derived from the latest persisted result.
- Successful retries clear the active post-change failure and do not duplicate
  deterministic stage events.

### Impact evidence

- Canonicalized repository-relative paths before relationship matching.
- Persisted every validated changed file in `impact.changed_files`.
- Separated changed-file evidence from repository-verified cross-file
  relationships in the UI.
- Kept zero relationships as an honest result when the repository graph contains
  no matching link.

### UI state

- The failed Review/Documentation view displays an agent-specific safe error code,
  HTTP status when available, retry eligibility and the corrective action.
- Retry remains explicit. Navigation never starts an agent.
- Existing React Query mutation handling writes the returned run into the exact
  run query and run-list cache immediately, so successful retry state appears
  without timeline switching or a page reload.

## Files changed by this repair

- `ai/agents/impact_analyzer/main.py`
- `ai/agents/post_change_schemas.py`
- `ai/llm/gemini_client.py`
- `backend/.env.example`
- `backend/app/services/workflow_service.py`
- `backend/app/tests/ai/llm/test_gemini_client.py`
- `backend/app/tests/ai/workflow/test_post_change_agents.py`
- `backend/app/tests/api/test_workflows_api.py`
- `frontend/src/features/workflow/api/workflowApi.ts`
- `frontend/src/features/workflow/components/PostChangePanel.tsx`
- `frontend/src/features/workflow/pages/WorkflowPage.tsx`
- `frontend/src/features/workflow/styles/workflow-workspace.css`
- `docs/sprint/day-10/section-07/SECTION_07_VISUAL_REDESIGN_AUDIT.md`
- `docs/sprint/day-10/section-07/SECTION_07_POST_CHANGE_AGENT_REPAIR.md`

`backend/app/core/config.py` was verified to resolve the same
`gemini-3.6-flash` default. The ignored local `backend/.env` model setting was
aligned without printing or modifying its secret values.

Other modified workflow files visible in the checkout belong to the preceding
Section 07 visual/publication work and were preserved.

## Verification

| Check | Result |
| --- | --- |
| Frontend workflow state/rendering tests | PASS — 68/68 |
| Impact deterministic tests (including normalized paths and zero relationships) | PASS — 5/5 selected |
| Gemini safe classification/schema tests | PASS — 5/5 selected |
| Post-change API success, Review failure/retry and Documentation failure/retry | PASS — 3/3 selected against the dedicated test database |
| Explicit isolated-runner evidence API test | PASS — 1/1 selected with a mocked approved runner result |
| Publication binding and Not-run acknowledgment API test | PASS — 1/1 selected against the dedicated test database |
| Frontend production build | PASS — 2,054 modules; existing large-chunk advisory only |
| Frontend lint | PASS |
| Changed Python source compilation | PASS |

The new coroutine tests for the exact 404/no-retry, 503/one-retry and
non-schema-400/no-retry paths were added. On this Windows host, the repository's
pytest async runner did not terminate for those isolated coroutine cases and was
interrupted after the bounded wait. The same error classifier passed synchronously,
and the service-level async retry/persistence paths passed through the API tests.
This runner issue is recorded rather than treated as a passing result.

No live provider verification was attempted because the task explicitly forbids
unapproved Gemini usage. The backend must be restarted before the running process
loads the updated environment model.

## Agent assessment

| Agent | Assessment | Evidence / remaining limitation |
| --- | --- | --- |
| Impact Analysis | **PASS** | All validated changed paths are retained; repository relationships are normalized and remain evidence-backed. |
| Testing Agent | **PARTIAL** | Unavailable execution is represented truthfully and the opt-in runner path is regression-tested. Real Kotlin/Android tests remain Not run because no approved disposable Android runner is configured. |
| Review Agent | **PARTIAL** | Retired-model root cause, failure classification, bounded retry and saved recovery are fixed. A live provider success remains unverified by instruction. |
| Documentation Agent | **PASS** | Deterministic API test proves successful Review retry unblocks Documentation and a Documentation retry reuses saved Review evidence. |
| Publication Agent | **PASS** | Readiness, proposal binding, human approval and Not-run acknowledgment gates pass deterministic API coverage. No publication was executed. |

## Remaining blockers

- Restart the backend to load `gemini-3.6-flash` before manually retrying the
  saved Review stage.
- A live Review result still depends on a valid API key, available provider quota
  and network access. These were intentionally not exercised.
- Kotlin/Android execution needs a separately approved, bounded disposable runner;
  DevPilot must continue to show **Not run** until that capability exists.
- Historical generic failure events cannot be retroactively assigned an HTTP
  category. New attempts persist the safe classification.

## References

- Gemini 2.0 Flash retirement notice:
  <https://ai.google.dev/gemini-api/docs/models/gemini-2.0-flash>
- Current Gemini model list:
  <https://ai.google.dev/gemini-api/docs/models>

