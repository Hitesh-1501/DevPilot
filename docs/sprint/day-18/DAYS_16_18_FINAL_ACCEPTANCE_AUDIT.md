# Days 16–18 Final Acceptance Audit

Date: 2026-11-05  
Branch: `codex/knowledge-base-solution-reuse`

## Feature trace

1. Day 16 stores public, reviewed terminal issue → solution → lesson knowledge with exact
   workflow/report/review/publication/source provenance and idempotent ingestion.
2. Day 17 ranks eligible same-repository knowledge deterministically and supports a bounded,
   explicit no-AI reuse selection persisted with new analysis records.
3. Day 18 exposes repository-scoped search/detail UI and integrates explicit candidate selection
   into AI Analysis without weakening approval, source, task or publication boundaries.

## Final requirements assessment

| Area | Evidence | Verdict |
|---|---|---|
| Backward-compatible schema | upgrade/downgrade/re-upgrade migration tests | PASS |
| Reviewed terminal ingestion | persisted API/service tests | PASS |
| Idempotency and stale evidence | persisted tests and evidence digest checks | PASS |
| Account/repository ownership | persisted cross-account tests | PASS |
| Revocation/unavailability | repository guard and retrieval exclusion tests | PASS |
| Private policy | ingestion/reuse blocked; retrieval query public-only | PASS (policy remains pending) |
| Deterministic matching | title/labels/keywords/source/recency tests | PASS |
| Stable bounded results | score/tie/bound tests | PASS |
| Prompt-injection containment | text-only normalization and prompt boundary tests | PASS |
| No-AI preview/selection | endpoint/UI contract tests | PASS |
| Analysis/planning propagation | service/prompt tests | PASS |
| No automatic plan/workflow/publication | API/UI boundary tests | PASS |
| Knowledge search/detail UI | build, lint, frontend regressions | PASS |
| Responsive visual acceptance | localhost unavailable to in-chat browser | BLOCKED |
| Live provider/GitHub behavior | prohibited/not required for deterministic scope | NOT RUN |

## Test ledger

- Frontend: **187 passed**, build PASS, lint PASS.
- Focused Day 16–18 persisted suite: **25 passed**.
- Focused no-database AI/prompt/reporting: **16 passed**.
- Full deterministic backend: **755 passed, 24 skipped, 19 deselected**.
- Python compileall: PASS.
- Migrations: one Alembic head (`e8f9a0b1c2d3`); migration acceptance tests PASS.
- Diff whitespace: PASS.

Twenty-four skips are environment/optional tests reported by the suite. Nineteen deselections are
the explicitly excluded `docker_runner` and `live_github` markers. No skipped or deselected check
is represented as a pass.

## Security invariants retained

- Knowledge is scoped to the authenticated account and exact repository.
- Retrieval cannot grant repository/file/task authorization.
- Reused text is bounded and labelled untrusted in prompts and UI.
- Analysis is still explicit; plan approval and publication approval remain separate.
- No live provider, GitHub write, automatic workflow start or developer database mutation occurred.

## Overall verdict

**PARTIAL**.

The Days 16–18 feature is development-complete and passes deterministic, persisted, migration,
build and lint acceptance. Full acceptance is withheld because authenticated browser/responsive
evidence is blocked and the private retention policy remains intentionally unapproved.

