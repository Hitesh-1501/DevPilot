# Final Stabilization — Batch C Cleanup Audit

Date: 2026-11-06  
Branch: `codex/final-stabilization-release`  
Starting revision: `50eaca3` (`detect internet loss and restore protected sessions safely`)

## Scope and safety

This was a conservative repository and documentation cleanup. The starting tree
was clean. No branch change, dependency update, API/schema change, migration,
commit, push, merge, deployment, GitHub write, AI-provider call, or developer/
production database mutation occurred.

The inventory traced static imports, route imports, QA fixture imports, asset
references, tests, startup/configuration files, migration history, scripts, and
historical documentation. A file was removed only when it had no runtime/test/
documentation consumer and its content independently proved it obsolete. Names
alone were not used as deletion evidence.

## Confirmed cleanup findings

1. Four frontend assets were unreachable from source, styles, HTML, build
   configuration, or QA fixtures. Two were Vite/React starter logos; two were
   superseded artwork (`landing-hero-illustration.png` and other active assets are
   still referenced).
2. Six feature `index.ts` files contained only `export {};` and had no importers.
   They provided no public barrel contract.
3. `backend/test_localsystem.txt` contained only `I have run` and had no consumer.
4. The root `package-lock.json` described an empty package and had no matching
   root `package.json`; frontend dependency locking remains in
   `frontend/package-lock.json`.
5. Root `pytest.toml` is not a pytest configuration filename, targeted only the
   historical root stub suite, and was not consumed by the authoritative
   `backend/app/tests` suite, which uses `backend/pytest.ini`.
6. Four numbered CSS names obscured their actual ownership. All production,
   test, and QA fixture references could be traced and updated atomically.
7. `SETUP_COMPLETE.md` described only the initial scaffold and made current-tense
   claims that no longer matched the project. It was historically useful, so it
   was archived with an explicit warning instead of deleted.
8. The documentation landing page linked to nonexistent deployment/testing/
   release-note directories. The API guide also described a raw GitHub token as
   the application bearer token and listed stale endpoints. The developer guide
   referenced a nonexistent frontend test script and unsafe undifferentiated
   backend test command.

## Files renamed

| Previous path | Current path | Reason |
|---|---|---|
| `frontend/src/styles/section-04-target.css` | `frontend/src/styles/repository-issue-pages.css` | Styles repository and issue pages; the sprint number was not ownership. |
| `frontend/src/features/issues/styles/section-05.css` | `frontend/src/features/issues/styles/analysis-plan-workspace.css` | Shared by AI Analysis and Engineering Plan. |
| `frontend/src/features/workflow/styles/section-06.css` | `frontend/src/features/workflow/styles/workflow-execution.css` | Base execution workspace, stages, activity, and diff presentation. |
| `frontend/src/features/workflow/styles/section-06-1.css` | `frontend/src/features/workflow/styles/workflow-execution-refinements.css` | Ordered workflow review/responsive refinements. |
| `SETUP_COMPLETE.md` | `docs/archive/legacy-setup-summary.md` | Preserved bootstrap provenance without presenting it as current status. |

Updated consumers include `App.tsx`, Analysis/Plan pages, `WorkflowPage.tsx`, the
Day 11 CSS contract tests, and `frontend/qa/workflow-task4.tsx`. Historical audit
documents retain their original filenames because they describe the checkout at
that time.

## Files deleted

| File | Safe-removal evidence |
|---|---|
| `frontend/src/assets/react.svg` | Unreferenced Vite starter asset. |
| `frontend/src/assets/vite.svg` | Unreferenced Vite starter asset. |
| `frontend/src/assets/devpilot-ai-workflow.png` | No source/style/HTML/QA reference; superseded by active workflow UI. |
| `frontend/src/assets/hero.png` | No source/style/HTML/QA reference; active landing page imports `landing-hero-illustration.png`. |
| `frontend/src/features/engineering-plan/index.ts` | Empty module; no importers. |
| `frontend/src/features/issues/index.ts` | Empty module; no importers. |
| `frontend/src/features/profile/index.ts` | Empty module; no importers. |
| `frontend/src/features/reports/index.ts` | Empty module; no importers. |
| `frontend/src/features/repositories/index.ts` | Empty module; no importers. |
| `frontend/src/features/settings/index.ts` | Empty module; no importers. |
| `backend/test_localsystem.txt` | Unreferenced one-line local execution marker. |
| `package-lock.json` | Empty root lockfile with no root package manifest; frontend lockfile retained. |
| `pytest.toml` | Ineffective nonstandard config; authoritative `backend/pytest.ini` retained. |

## Documentation consolidation

- Replaced `docs/README.md` with a compact canonical index that distinguishes
  current guides from revision-specific sprint evidence.
- Corrected `docs/developer-guide/README.md` to use the real manifests, safe AI
  test boundary, guarded persisted-suite warning, current server commands, and
  actual project layout.
- Corrected `docs/api/README.md` to point to generated OpenAPI, document route
  groups, use DevPilot access-token semantics, and retain mutation/approval
  safety boundaries.
- Archived rather than erased the bootstrap setup record.
- Preserved all acceptance reports, diagrams, screenshots, final-report assets,
  migration evidence, and security decisions.

## Conservative retain decisions

The following were retained because external/runtime use could not be ruled out
or because project rules require their history:

- all 23 Alembic migration revisions and schema support files;
- all authoritative `backend/app/tests` and historical root `tests/` files;
- `shared/`, `ai/agents/scoping/`, `ai/workflows/`, `github/webhooks/`, and the
  legacy `backend/app/config/` package despite no current static importer;
- Day-specific smoke/verification scripts and `Makefile` pending a separately
  scoped script-contract review;
- QA fixtures, Docker runner definitions, screenshots, report-generation work
  files, rendered report artifacts, and all sprint/security audits;
- the minimal root `README.md`, because the final GitHub README is explicitly
  reserved for Batch E;
- ignored local `.env` and `.coverage` files, which were not tracked or modified.

No tracked credential file, cache, virtual environment, build output, Python
bytecode, or log was found. Only `.env.example` files are tracked.

## Verification

| Check | Result |
|---|---:|
| Full frontend Node suite | PASS — 197 passed, 0 failed |
| Frontend production build | PASS — 2,095 modules; existing chunk-size warning only |
| ESLint | PASS — 0 errors |
| Focused deterministic AI/orchestration suite | PASS — 18 passed, 7 dependency deprecation warnings |
| Guarded persisted Reports/Knowledge/Auth/Repository API suite | PASS — 23 passed, 7 dependency deprecation warnings |
| Python compilation (`backend/app`, `ai`, `github`, `shared`) | PASS |
| FastAPI/OpenAPI construction | PASS — 56 paths, 65 registered routes |
| Alembic heads | PASS — one head, `e8f9a0b1c2d3` |
| Legacy stylesheet/asset reference scan | PASS — no active source references |
| `git diff --check` | PASS |

The first sandboxed AI pytest process stalled before output because of the known
Windows async socket restriction. It was stopped and the identical deterministic
command passed outside that socket sandbox. Persisted tests used the suite's hard
`*_test` database guard, isolated Redis database, mock LLM fixture, and disabled
live GitHub credentials.

## Behavior and limitations

No intended application behavior changed. Imports and built CSS are equivalent
apart from descriptive paths/comments. Browser acceptance was not necessary to
claim visual changes because no style rules were changed; production compilation
and the existing UI contract tests verified the moves.

Potentially stale script/stub packages remain intentionally documented rather
than deleted. Their removal or modernization requires a separate owner/runtime
contract review. The root README remains intentionally unfinished for Batch E.

## Verdict

**PASS for Batch C cleanup scope.** The verified obsolete set was removed,
descriptive ownership improved, documentation was consolidated, and all executed
regressions passed. No uncertain file was deleted.
