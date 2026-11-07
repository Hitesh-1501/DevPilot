# Final Stabilization — Batch C File Inventory

Inventory date: 2026-11-06  
Branch: `codex/final-stabilization-release`

## Method

The pre-cleanup tree contained 936 files returned by `rg --files`. Classification
used direct/static imports, route declarations, package/build manifests, tests,
QA fixtures, dynamic/runtime file access, migration ancestry, documentation
citations, and Git history where ownership was unclear. The cleanup removes 13
files and adds three Batch C reports, leaving 926 repository files when this
report is included.

Classification precedence is: explicit path exceptions below, then the directory
class. This makes the inventory exhaustive without repeating hundreds of
same-purpose test, migration, screenshot, and sprint-evidence paths.

## Exhaustive classification

| Path set | Classification | Evidence / handling |
|---|---|---|
| `frontend/src/**` except deleted paths listed below | Required and active | Imported by production routes/components/styles, included by TypeScript/Vite, or exercised by frontend contracts. Build and 197 tests pass. |
| `frontend/qa/**` | Legacy but required | Manual visual fixture still imports real workflow components/styles; imports updated. |
| Frontend manifests/config (`frontend/*`) | Required and active | Vite, TypeScript, PostCSS/Tailwind, ESLint, package manifest/lock, HTML, env example. |
| `backend/app/**` excluding `backend/app/tests/**` and uncertain exceptions below | Required and active | FastAPI router/service/repository/model/schema runtime; OpenAPI imports 56 paths. |
| `backend/app/tests/**` | Required and active verification | Authoritative backend/AI suite; 117 files retained. |
| `backend/alembic/**` | Legacy but required | Complete ordered migration history; 23 revisions and one verified head. |
| `backend/scripts/**` | Legacy but required / uncertain | Operational migration, data, smoke, and verification tools; retained pending explicit script review. |
| Backend manifests/config (`backend/*`) | Required and active | Requirements, Alembic and pytest configuration, env example. |
| `ai/**` except uncertain exceptions below | Required and active | Agent, graph, prompt, evidence, controlled runner, reporting, and knowledge implementation; focused suite passes. |
| `github/**` except uncertain exception below | Required and active | GitHub OAuth/read/publication clients and safety utilities used by backend/AI. |
| `docker/test-runner/**` | Required and active configuration | Approved isolated language-runner recipes; retained without building/running heavy images. |
| `docs/README.md`, `docs/{api,ai,architecture,database,developer-guide}/**` | Required and active documentation | Current contributor and architecture entry points. |
| `docs/sprint/**` | Legacy but required evidence | Revision-specific implementation/security/acceptance record; never treated as current source truth automatically. |
| `docs/report/**` | Legacy but required project evidence | Final-year report, diagrams, sources, render/verification work, and supporting material. |
| `docs/archive/**` | Legacy but required | Explicitly labelled historical records. |
| Root `AGENTS.md`, `.gitignore`, `.env.example`, `LICENSE`, `docker-compose.yml`, `pyrightconfig.json` | Required and active configuration | Repository rules, safe ignore/example files, licensing, local services, typing config. |
| Root `README.md`, `Makefile` | Uncertain — retain | README is reserved for Batch E. Make targets include historical assumptions and need a separately scoped cross-platform/safety review. |
| `tests/**` | Legacy but required | Historical root test scaffolding; project rules explicitly prohibit deleting tests merely because they are old. |

## Uncertain paths retained

These paths have no current static importer or have a legacy/extension role, but
deletion was not proven safe against external entry points, scripts, or planned
architecture:

- `shared/**`
- `backend/app/config/**`
- `ai/agents/scoping/**`
- `ai/workflows/**`
- `github/webhooks/**`
- `backend/scripts/day4_smoke_server.py`
- `backend/scripts/day9_1_smoke_server.py`
- `backend/scripts/verify_day4.py`
- root `Makefile`
- root `tests/**`

They remain **Uncertain — retain**, not “unused.”

## Confirmed unused / duplicate / obsolete files removed

### Unreachable assets

- `frontend/src/assets/react.svg`
- `frontend/src/assets/vite.svg`
- `frontend/src/assets/devpilot-ai-workflow.png`
- `frontend/src/assets/hero.png`

### Empty unreferenced barrels

- `frontend/src/features/engineering-plan/index.ts`
- `frontend/src/features/issues/index.ts`
- `frontend/src/features/profile/index.ts`
- `frontend/src/features/reports/index.ts`
- `frontend/src/features/repositories/index.ts`
- `frontend/src/features/settings/index.ts`

### Obsolete generated/marker/config files

- `backend/test_localsystem.txt`
- root `package-lock.json`
- root `pytest.toml`

## Renamed active files

- `section-04-target.css` → `repository-issue-pages.css`
- `section-05.css` → `analysis-plan-workspace.css`
- `section-06.css` → `workflow-execution.css`
- `section-06-1.css` → `workflow-execution-refinements.css`
- root `SETUP_COMPLETE.md` → `docs/archive/legacy-setup-summary.md`

See `FINAL_BATCH_C_CLEANUP_AUDIT.md` for every updated consumer and the specific
safe-removal evidence.

## Tracked-artifact audit

- Tracked real `.env`: none.
- Tracked virtual environment/cache/build/log/bytecode: none found.
- Tracked examples: root, backend, and frontend `.env.example` retained.
- Ignored local `.env` and `.coverage`: present locally, not inspected for values,
  not modified, and not included in repository cleanup.
- Migrations, test fixtures, security rules, licenses, and required configuration:
  retained.
