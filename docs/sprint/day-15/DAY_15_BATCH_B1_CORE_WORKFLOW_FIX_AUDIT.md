# Day 15 Batch B.1 Core Workflow Fix Audit

Date: 2026-11-02

Branch: `codex/day-15-workflow-final-audit`

Verdict: **PASS for the deterministic and isolated persisted scope**

## Scope and safety

This batch changed only D15-A-001 and D15-A-002. It did not create a GitHub
branch, commit or pull request, call a live AI provider, change a database schema,
or use development/production database rows. Persisted API tests used the guarded
`*_test` PostgreSQL database and isolated Redis database selected by the existing
backend test harness.

Plan approval, immutable task scope, pinned source identity, trusted originals,
patch validation, separate publication review/approval and explicit publication
confirmation remain mandatory.

## Confirmed root causes

### D15-A-001 — coding was coupled to publication permission

`WorkflowService.execute_task` correctly used `BranchManager` to verify the pinned
source before reading originals, but `prepare_isolated_branch` also required
`push`/`maintain`/`admin` and queried the future remote publication branch. The
method returned proposal metadata and performed no remote write, so both checks
belonged to publication rather than coding.

### D15-A-002 — mixed task outcomes were rejected

Post-change orchestration already accepted reviewed inspection findings alongside
validated code proposals. `PublicationService.proposal_snapshot`, however,
required `code_change` on every completed task. A valid mixed workflow therefore
completed review/documentation but could never form a publication snapshot.

## Corrections implemented

### Local coding proposal boundary

- Coding now verifies readable repository metadata, the configured source branch
  and the exact pinned source SHA.
- Coding no longer requires GitHub write permission and does not query whether the
  future publication branch already exists.
- Saved branch intent is explicitly `proposed_local`, `created: false`,
  `verified: false`. It is not represented as a remote branch.
- Revoked source read access and a changed source SHA still fail before AI
  generation or source proposal creation.
- The frontend labels this evidence as a proposed publication branch and states
  that no remote branch was created.

### Publication boundary

- Publication preparation still revalidates current repository write permission,
  pinned base branch/SHA and now the absence of the intended remote branch.
- Publication execution repeats the branch collision check before blob, tree,
  commit or branch mutations. PR-only resume continues to use its separate remote
  evidence reconciliation contract.
- Existing sanitized GitHub error mapping remains unchanged.

### Mixed code and inspection tasks

`proposal_snapshot` now requires each task to be completed with exactly one valid
outcome:

- a validated `CodeChangeResult`; or
- an explicitly reviewed `InspectionArtifact` bound to the exact task, plan,
  pinned source revision and approved file scope.

Only validated code changes produce `PublishFile` entries. Reviewed inspection
artifacts contribute a canonical SHA-256 binding to the proposal snapshot, and
therefore to the human review, draft and final approval digests. Inspection text
is never published as repository source. At least one validated code proposal is
required, so inspection-only publication remains denied.

The inspection binding is conditional, preserving the historical digest shape
for code-only workflows.

## Files changed

- `github/branches/fetcher.py`
- `github/publication.py`
- `backend/app/services/publication_service.py`
- `backend/app/tests/ai/workflow/test_git_branch_isolation.py`
- `backend/app/tests/api/test_workflows_api.py`
- `backend/app/tests/api/test_publication_api.py`
- `frontend/src/features/workflow/api/workflowApi.ts`
- `frontend/src/features/workflow/components/CodeChangeViewer.tsx`
- `frontend/src/features/workflow/day15BatchB1.test.mjs`
- `docs/sprint/day-15/DAY_15_BATCH_B1_CORE_WORKFLOW_FIX_AUDIT.md`
- `docs/sprint/day-15/DAY_15_BATCH_B1_ACCEPTANCE_MATRIX.md`
- `docs/sprint/day-15/DAY_15_REQUIREMENTS_GAP_MATRIX.md`
- `docs/sprint/day-15/DAY_15_FIX_PLAN.md`

No dependency or migration was added.

## Verification evidence

| Check | Result |
|---|---|
| Branch intent unit regressions | PASS — 7 tests |
| Focused new persisted workflow/publication cases | PASS — all 11 cases (one test expectation was corrected from raw 400 to the established sanitized 409 contract, then passed) |
| Full workflow + publication API files | PASS — 75 tests |
| Day 14 private publication safeguards | PASS — 12 tests |
| Full frontend Node suite | PASS — 179 tests |
| Frontend production build | PASS |
| ESLint | PASS |
| Python compilation (`ai`, `backend/app`, `github`) | PASS |
| `git diff --check` | PASS |

The frontend build retains the existing Vite large-chunk advisory; it is not a
Batch B.1 failure. Backend runs retain seven third-party Pydantic/Python 3.13
deprecation warnings.

## Acceptance result

- Read-only repository access can generate a validated local proposal: **PASS**.
- Coding performs zero GitHub POST/PATCH operations: **PASS**.
- A future remote branch collision does not block coding: **PASS**.
- Revoked source read access blocks before generation: **PASS**.
- Publication still requires current write permission: **PASS**.
- Collision is checked at the publication boundary before mutation: **PASS**.
- Mixed code + reviewed-inspection workflow reaches publication readiness:
  **PASS**.
- Publishable files contain only validated code: **PASS**.
- Inspection-only publication is denied: **PASS**.
- Changed or foreign inspection evidence is rejected or makes prior review and
  approval stale: **PASS**.
- Code-only and public/private publication behavior remain compatible: **PASS**.

## Remaining limitations

- No live GitHub request or remote write was made. Live permission behavior remains
  covered only by deterministic provider fixtures, as required by this batch.
- No paid AI request or browser visual session was needed. The only frontend change
  is truthful local-versus-remote branch presentation and was verified by the
  Node contract suite, build and lint.
- D15-A-003 and D15-A-004 remain open for the separately authorized Batch B.2.

