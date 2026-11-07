# DevPilot developer guide

DevPilot is a React/TypeScript frontend with a FastAPI, PostgreSQL, Redis, GitHub,
and LangGraph-backed application layer. Read [`AGENTS.md`](../../AGENTS.md) before
changing the project; it defines the safety, architecture, and verification
boundaries.

## Prerequisites

- Node.js and npm compatible with `frontend/package-lock.json`
- Python compatible with `backend/requirements.txt`
- PostgreSQL and Redis for persisted API/integration checks
- GitHub OAuth and an AI provider only for explicitly authorized live testing

## Local setup

Use the checked-in examples as templates and never commit real credentials.

```powershell
Copy-Item .env.example .env
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env

python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt

Set-Location frontend
npm.cmd install
```

Review every environment value before starting services. In particular, use a
dedicated `_test` PostgreSQL database and isolated Redis when running persisted
tests. Never point tests at a developer or production database.

## Development servers

From separate terminals:

```powershell
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir backend --reload

Set-Location frontend
npm.cmd run dev
```

The backend exposes its generated OpenAPI UI at `/docs`; the frontend defaults to
Vite's configured development origin.

## Verification

Frontend commands run from `frontend/`:

```powershell
node --test
npm.cmd run build
npm.cmd run lint
```

For read-only deterministic AI checks from the repository root:

```powershell
$env:PYTHONPATH = "$PWD;$PWD/backend"
backend/.venv/Scripts/python.exe -m pytest backend/app/tests/ai --confcutdir=backend/app/tests/ai -q
```

The persisted backend suite is `backend/app/tests`. Inspect its fixtures before
running it: collection creates/writes a `_test` database, Redis must be isolated,
and live-provider tests must remain opt-in. Root `tests/` contains historical
scaffolding and is not the authoritative backend suite.

Useful non-mutating checks:

```powershell
$env:PYTHONPATH = "$PWD;$PWD/backend"
backend/.venv/Scripts/python.exe -m compileall backend/app ai github shared
backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini heads
git diff --check
```

## Project layout

- `frontend/src/` — React routes, features, shared layout, state, and styles
- `backend/app/` — FastAPI routers, services, repositories, schemas, and models
- `ai/` — agents, prompts, controlled execution, graph, and evidence tooling
- `github/` — GitHub read/publication client boundaries
- `backend/alembic/` — ordered schema migration history
- `backend/app/tests/` — authoritative backend/AI regression tests
- `docs/` — current guides plus historical verification evidence

See the [documentation index](../README.md) for architecture, API, database, and
current stabilization evidence.
