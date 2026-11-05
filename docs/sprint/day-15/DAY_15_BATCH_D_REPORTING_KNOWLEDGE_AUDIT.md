# Day 15 Batch D — Reporting, Knowledge and Impact Audit

Date: 2026-11-05  
Branch: `codex/day-15-workflow-final-audit`  
Scope: D15-A-006, D15-A-007 and D15-A-012 only

## Outcome

Batch D implements the deterministic Reporting Agent, versioned evidence artifacts,
an explicit public-repository knowledge lifecycle, and bounded dependency-manifest
analysis. Private repository knowledge ingestion remains disabled pending approval of
`DAY_15_KNOWLEDGE_RETENTION_POLICY_PROPOSAL.md`.

No LLM, GitHub write, generated-code execution or development database was used.

## Reporting Agent (D15-A-006)

- `ai/reporting/main.py` is now a deterministic renderer. It has no provider client.
- `WorkflowReportArtifact` stores immutable schema/version, workflow/repository/account
  scope, pinned source identity, outcome, evidence digest and rendered artifact.
- Regeneration hashes the exact saved workflow/task/post-change/publication evidence.
  The same evidence returns the same row; changed evidence creates the next version.
  Database uniqueness also prevents concurrent duplicate artifacts.
- Reading an artifact after its bound workflow evidence changes fails with
  `REPORT_ARTIFACT_STALE`; the UI requires explicit generation of the next version.
- Artifacts preserve `not_run` testing, failures, pending publication steps and saved
  errors. They do not turn recommendations into executed tests or proposal files into
  commits.
- Provenance contains saved workflow, engineering-plan and (when present) publication
  identities. Existing lifecycle helpers remain authoritative.
- API:
  - `POST /api/v1/reports/{run_id}/artifact` — explicit idempotent generation.
  - `GET /api/v1/reports/{run_id}/artifact` — latest saved version.
- Report Details now exposes an explicit Generate/Refresh evidence action and displays
  version, source revision, provenance count and remaining saved steps. Viewing a page
  does not generate an artifact.

## Knowledge Base (D15-A-007)

- `SolutionKnowledge` is scoped by repository and GitHub account and linked to one
  exact report digest.
- Ingestion is an explicit POST and requires all of:
  - current owner access;
  - repository currently available;
  - public repository;
  - terminal `completed` lifecycle with persisted `pr_created` publication;
  - saved human publication review decision `approved`;
  - current evidence report.
- Knowledge stores a bounded summary, title, normalized keywords, source revision and
  evidence digest. It does not store source, patches, prompts or provider context.
- Duplicate ingestion returns the same row.
- Retrieval is parameterized, repository/account scoped, limited to 1–10 rows and at
  most eight query terms. Unavailable/revoked repository access returns no results.
- Every result is labelled `untrusted_supplemental`; the API contract states that it
  cannot authorize an action or file scope. Query text never changes authorization.
- Cross-account and prompt-like query regression checks returned no foreign data.
- Private ingestion returns `PRIVATE_KNOWLEDGE_POLICY_REQUIRED`. No private retention
  or deletion behavior was silently introduced.

API:

- `POST /api/v1/reports/{run_id}/knowledge`
- `GET /api/v1/knowledge?repository_id=...&query=...&limit=...`

## Impact Analysis (D15-A-012)

New bounded parsers (200 KiB per changed manifest) cover:

| Manifest | Evidence |
|---|---|
| `package.json` | npm dependency sections |
| `requirements*.txt` | direct named requirements; URLs/includes fail closed |
| `pyproject.toml` | PEP 621, optional groups and Poetry dependency maps |
| `go.mod` | direct `require` directives and blocks |
| `Cargo.toml` | dependency/dev/build dependency maps |
| `pom.xml` | Maven group/artifact/version/scope |

Each supported change records parsed status, before/after dependency counts and exact
added/removed/changed values. Malformed manifests are labelled `malformed` with a
sanitized diagnostic. Gradle files and lockfiles remain explicitly `unsupported`;
no dependency relationship is inferred from them. Result lists are bounded and
truncation is explicit.

## Files changed

- `ai/reporting/main.py`
- `ai/agents/impact_analyzer/main.py`
- `ai/agents/impact_analyzer/manifests.py`
- `ai/agents/post_change_schemas.py`
- `backend/alembic/versions/c6d7e8f9a0b1_reporting_knowledge_artifacts.py`
- `backend/app/models/__init__.py`
- `backend/app/models/reporting.py`
- `backend/app/repositories/reporting_repository.py`
- `backend/app/schemas/reporting.py`
- `backend/app/services/reporting_service.py`
- `backend/app/api/v1/application.py`
- `backend/app/tests/ai/workflow/test_post_change_agents.py`
- `backend/app/tests/ai/workflow/test_reporting_agent.py`
- `backend/app/tests/api/test_reporting_knowledge_api.py`
- `backend/app/tests/migrations/test_day15_batch_d_reporting_migration.py`
- `frontend/src/features/application/api/applicationApi.ts`
- `frontend/src/features/application/pages/ReportDetailsPage.tsx`
- `frontend/src/features/application/styles/application.css`
- `docs/sprint/day-15/DAY_15_FIX_PLAN.md`
- `docs/sprint/day-15/DAY_15_REQUIREMENTS_GAP_MATRIX.md`
- the four Batch D deliverables.

No dependency was added.

## Verification

| Check | Result |
|---|---|
| Reporting/manifest deterministic tests | PASS — 8 |
| Reporting/knowledge persisted API tests | PASS — 2 |
| Reporting + application metrics + publication regressions | PASS — 25 |
| Focused post-change API regressions | PASS — 3 (55 deselected) |
| Migration downgrade/re-upgrade/head | PASS — 1 |
| Python compileall | PASS |
| Frontend production build | PASS |
| Frontend ESLint | PASS |
| Frontend Node source/behavior suite | 177 PASS, 2 FAIL |

The two frontend failures are in pre-existing
`workflowWorkspaceState.test.mjs` expectations for mixed inspection handoff and the
manual-action label. Batch D does not modify `workflowWorkspaceState`; both failures
are carried to Batch E and are not hidden or weakened here.

## Remaining limitations

- Private knowledge ingestion and any private-specific retention/deletion lifecycle
  are blocked pending explicit policy approval.
- Retrieval is bounded deterministic lexical matching, not embeddings or semantic
  ranking. This is deliberate and keeps supplemental text outside authorization.
- Authenticated browser rendering of the report banner remains for Batch E.
- Gradle and lockfile dependency analysis remains explicit unsupported evidence.
- No live provider, GitHub publication or heavy language runner was executed.

## Verdict

- D15-A-006: **PASS** for deterministic/persisted scope.
- D15-A-007: **PASS** for public, reviewed terminal evidence; **BLOCKED** for private
  knowledge pending policy approval.
- D15-A-012: **PASS** for the listed deterministic manifest formats; unsupported
  formats remain truthful.
- Batch D overall: **PARTIAL ACCEPTANCE** because private retention policy is not yet
  approved and two unrelated frontend baseline regressions remain for Batch E.
