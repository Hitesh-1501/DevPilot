# Day 15 Batch E — Final Integration and Acceptance Audit

Date: 2026-11-05  
Branch: `codex/day-15-workflow-final-audit`  
Baseline HEAD: `f1c673c add evidence reports, knowledge base and impact analysis`

## Verdict

**PARTIAL ACCEPTANCE.** All authorized deterministic and isolated-persistence Day
15 gates pass. No open P0/P1 implementation defect was reproduced. Full project
acceptance is not claimed because authenticated browser viewports, Day 13 Java and
Kotlin real-Docker execution, Day 14 live private GitHub acceptance and private
Knowledge Base policy approval remain pending.

No live AI provider, GitHub write, generated-code host execution, commit, push,
merge or development/production database mutation occurred.

## Batch D regression resolution

The two `workflowWorkspaceState.test.mjs` failures were stale fixtures:

- The mixed-inspection handoff used `downstreamRun()` whose default was a terminal
  `completed`/published run. Such a run must not expose a post-change mutation.
- The manual-action test also used the terminal default and expected a completion
  screen. The real lifecycle contract exposes saved Code Changes for
  `coding_complete` and keeps Impact Analysis pending until explicit handoff.

Both fixtures now explicitly use `status: coding_complete`, a completed coding
stage, and no post-change record. Assertions remain strict: terminal runs cannot
restart work, and coding-complete runs show `Not started · manual action`.

The full suite then exposed two additional stale safety fixtures:

- `StageStatus` expected neither `blocked` nor `cancelled`, despite both being
  persisted authoritative outcomes since Batch C.
- A publication test did not model the required pre-mutation remote branch absence
  check. It now returns a mocked GitHub 404 before simulating the lost blob response.
  The test still asserts one mutation attempt and mandatory reconciliation.

These are contract corrections, not weakened assertions.

## Functional acceptance

| Flow / invariant | Evidence | Result |
|---|---|---|
| Repository, issue, analysis and approved-plan binding | persisted API/source-identity suites | PASS |
| Repository understanding, task graph and coordinator | workflow API and LangGraph suites | PASS |
| Read-only local coding; no remote write | coding/publication boundary regressions | PASS |
| Mixed code + reviewed inspection | downstream and publication API regressions | PASS |
| Durable attempt ownership, duplicate/retry/cancel/lease | workflow API regressions | PASS |
| Impact/testing/review/documentation | deterministic agent and persisted API regressions | PASS |
| Separate human publication approval and `PUBLISH` | publication service/API/frontend regressions | PASS |
| PR reconciliation/idempotency/uncertain outcomes | mocked GitHub publication regressions | PASS |
| Reports/history lifecycle metrics | application/reporting regressions | PASS |
| Versioned report, stale recovery and empty state | isolated persisted reporting API tests | PASS |
| Public reviewed knowledge ingestion/retrieval | isolated persisted knowledge API tests | PASS |
| Private knowledge ingestion | returns policy-required block | PASS (intentional block) |
| Account/repository isolation and revocation | ownership/knowledge/security regressions | PASS |

The acceptance is composite deterministic evidence, not a claim that one browser
session performed every stage or that a real PR was created.

## Architecture documentation and harness

- Architecture now records the actual boundary: LangGraph owns bounded pre-coding
  preparation; persisted services own coding, downstream validation, reporting and
  publication through one transition/attempt contract.
- AI documentation no longer claims GPT-4, vector embeddings or generic shared
  memory. Gemini is the implemented provider and test clients are deterministic.
- Stale Week 4/5 comments in `ai/graph/state.py` were replaced with current behavior.
- The bounded Windows AI command is reproducible using system Python and
  `backend/app/tests/ai/conftest.py`. In the managed sandbox it stalls because local
  asyncio socket-pair creation is blocked; outside that sandbox it passed 375 tests.

Supported command:

```powershell
$env:PYTHONPATH='.;backend'
python -m pytest backend/app/tests/ai --confcutdir=backend/app/tests/ai -q `
  --ignore=backend/app/tests/ai/workflow/test_docker_runner.py `
  --ignore=backend/app/tests/ai/workflow/test_compiled_docker_runner.py `
  --ignore=backend/app/tests/ai/workflow/test_web_docker_runner.py
```

Real runner files remain opt-in and are not silently converted into host tests.

## Executed checks

| Check | Exact result |
|---|---|
| Focused workflow state | 35 passed |
| Full frontend Node suite | 179 passed, 0 failed |
| Bounded non-Docker AI suite | 375 passed, 0 failed, 7 warnings |
| Full guarded backend (`not live_github and not docker_runner`) | 745 passed, 24 skipped, 19 deselected, 16 warnings |
| Focused workflow/publication/reporting/impact | 97 passed, 7 warnings |
| Reporting/knowledge final empty-state checks | 2 passed, 7 warnings |
| Reporting/knowledge migration round trip | 1 passed, 7 warnings |
| Alembic heads | one head: `c6d7e8f9a0b1` |
| Frontend production build | PASS; existing >500 KiB chunk warning |
| Frontend ESLint | PASS |
| Python compileall (`ai`, `backend/app`, `github`) | PASS |
| `git diff --check` | PASS; line-ending warning only |

Warnings retained in the ledger: Python 3.13/Pydantic v1 deprecation warnings,
several existing AsyncMock un-awaited warnings in older GitHub fetcher tests, and
the Vite bundle-size warning. None was hidden or counted as a test failure.

## Browser and responsive acceptance

`127.0.0.1:5173` and `127.0.0.1:8000` were both unreachable. No safe authenticated
fixture session was available. Therefore 1440, 1024, 768 and 390 px browser,
keyboard, focus, loading/error, report-generation and history checks are **NOT
RUN**. Build and source-level tests are not substituted for rendered evidence.

## Files changed in Batch E

- `frontend/src/features/workflow/utils/workflowWorkspaceState.test.mjs`
- `backend/app/tests/ai/workflow/test_state.py`
- `backend/app/tests/github/test_publication.py`
- `backend/app/tests/api/test_reporting_knowledge_api.py`
- `ai/graph/state.py`
- `docs/architecture/README.md`
- `docs/ai/README.md`
- Day 15 final deliverables and the updated gap/fix plan

No dependency or schema change was added in Batch E.

## Remaining gates

1. Authenticated browser acceptance at all four required widths.
2. Day 13 Java/Kotlin approved immutable-runner evidence and Testing Agent browser
   acceptance, still deferred for the 8 GB development environment.
3. Day 14 designated live private GitHub read/revocation/org-policy checks; any
   remote write still requires separate explicit authorization.
4. Explicit approval or rejection of the private Knowledge Base retention policy.
5. Optional cleanup of pre-existing warnings and frontend bundle splitting; neither
   is a safety acceptance blocker.

Batch E stops here. No new development day is started.
