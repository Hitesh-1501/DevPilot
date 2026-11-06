# Day 16 Knowledge Foundation Audit

Date: 2026-11-05  
Branch: `codex/knowledge-base-solution-reuse`  
Scope: Days 16–18 unified branch, Batch A only

## Verdict

**PASS for the authorized deterministic public-repository foundation.** Private
knowledge ingestion remains intentionally blocked pending explicit approval of the
Day 15 retention policy.

## Baseline and safety

- `develop` was clean at `a31004f` and already contained the reviewed Day 14–15 work.
- This batch was implemented only on `codex/knowledge-base-solution-reuse`.
- No GitHub or Gemini call, remote write, development-database migration, commit,
  push, merge or deployment was performed.
- Database tests used the guarded `devpilot_db_pytest_test` database and isolated
  Redis test database selected by the existing test harness.

## Existing foundation audited

Day 15 already supplied `WorkflowReportArtifact`, `SolutionKnowledge`, deterministic
report rendering, public-only ingestion and repository/account-scoped retrieval. It
also supplied idempotency by report artifact and a fail-closed
`PRIVATE_KNOWLEDGE_POLICY_REQUIRED` response.

The minimum missing knowledge contract was:

| Area | Before Day 16 | Day 16 result |
|---|---|---|
| Issue | Title only | Bounded issue ID, number, title, state and labels |
| Solution | Generic task-count sentence | Human-approved documentation summary bound to the published proposal |
| Lessons | Not represented | Typed, bounded review/testing/impact/known-limitation lessons |
| Provenance | Workflow/report IDs were indirect | Explicit report, workflow, repository, plan, issue, source, review, draft and publication references |
| Staleness | Ingestion report was versioned, but old knowledge could remain searchable | Retrieval recomputes current evidence and excludes stale items |
| Search literals | SQL wildcard characters were not escaped | Literal `%`, `_` and backslash terms are escaped |

## Implementation

### Evidence and eligibility

- Reporting evidence schema version is now 2 and binds the current human review and
  documentation draft by IDs, proposal digests, draft version and a deterministic
  documentation content digest.
- Ingestion still requires an owned, available, public repository; an overall
  completed workflow; a saved `pr_created` publication; and human approval.
- The review proposal digest, publication proposal digest, draft proposal digest and
  published documentation version must agree.
- A blank reusable solution summary fails with `KNOWLEDGE_SOLUTION_REQUIRED`.
- Missing or stale documentation fails explicitly instead of producing generic
  knowledge.

### Stored data

New records store schema version 2 plus:

- bounded issue context without issue body, source, patch, prompt or provider payload;
- the approved implementation notes (or approved PR description fallback);
- bounded typed lessons from saved review recommendations, testing limitations,
  regression recommendations and known limitations;
- immutable evidence identifiers and digests needed to trace the record.

The original `summary` field remains populated for backward compatibility and text
search. Existing schema-version-1 rows remain readable with empty/default new fields.

### Retrieval

- API bounds remain query length 200, limit 1–10 and eight meaningful search terms.
- Repository ownership and availability remain database predicates.
- Up to 40 candidates are evaluated, but only current evidence-bound results are
  returned; stale rows are skipped.
- Retrieved content remains labelled `untrusted_supplemental` and cannot authorize
  task scope, file access, execution or publication.
- Repository deletion cascades knowledge; unavailable repositories return no results.

### Private repositories

Private ingestion was not enabled. The exact
`PRIVATE_KNOWLEDGE_POLICY_REQUIRED` behavior remains in place. No private retention,
retrieval or deletion behavior was added because
`DAY_15_KNOWLEDGE_RETENTION_POLICY_PROPOSAL.md` is still awaiting explicit approval.

## Files changed

- `ai/reporting/main.py`
- `backend/alembic/versions/d7e8f9a0b1c2_solution_knowledge_foundation.py`
- `backend/app/models/reporting.py`
- `backend/app/repositories/reporting_repository.py`
- `backend/app/schemas/reporting.py`
- `backend/app/services/reporting_service.py`
- `backend/app/tests/api/test_reporting_knowledge_api.py`
- `backend/app/tests/ai/workflow/test_reporting_agent.py`
- `backend/app/tests/migrations/test_day15_batch_d_reporting_migration.py`
- the three Day 16 documents in this directory

No dependency was added.

## Executed verification

| Check | Result |
|---|---|
| Knowledge API tests | 2 passed |
| Reporting migration tests | 2 passed |
| Deterministic Reporting Agent test | 1 passed |
| Python compilation (`backend/app`, `ai`) | Passed |
| Alembic heads | One head: `d7e8f9a0b1c2` |
| Frontend production build | Passed; existing large-chunk warning only |
| Frontend ESLint | Passed |
| `git diff --check` | Passed |

Covered behavior includes public/private eligibility, duplicate ingestion, exact
approval and documentation bindings, account isolation, bounded retrieval, literal
search characters, stale-evidence replacement, unavailable and deleted repositories,
migration rollback/re-upgrade and a legacy knowledge row.

The checked-in `backend/.venv` could not execute pytest because it contains an
incomplete pytest package. Tests were therefore run with the installed Python 3.13
runtime and the repository's guarded test harness. Seven existing Pydantic v1
deprecation warnings were emitted; no test failed.

## Remaining risks and Batch A boundaries

- Similar-issue ranking and reuse in AI context are Day 17 work; this batch only
  establishes trustworthy data and bounded retrieval.
- Frontend knowledge browsing/citations are Day 18 work; compatibility was verified by
  build and lint, not an authenticated browser flow.
- Candidate freshness checks are intentionally bounded but currently perform a small
  number of per-workflow reads. Day 17 should retain the hard bound and may batch these
  reads if retrieval volume justifies it.
- No live GitHub, AI or private-repository acceptance was run or claimed.

