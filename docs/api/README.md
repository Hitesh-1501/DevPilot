# DevPilot API guide

The FastAPI application defines the authoritative contract. With the backend
running locally, use:

- OpenAPI UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`
- Versioned API prefix: `/api/v1`

Do not maintain a second hand-written list of every operation here; inspect the
generated contract or the routers under `backend/app/api/v1/`.

## Route groups

| Group | Router | Responsibility |
|---|---|---|
| Health | `health.py` | Service availability |
| Authentication | `auth.py` | GitHub OAuth, session exchange/refresh, current user |
| GitHub/repositories | `github.py` | Authorized repository discovery, sync, configuration |
| Issues and planning | `issues.py` | Issue sync, analysis, engineering plans, decisions |
| Workflows/publication | `workflows.py` | Runs, tasks, agents, cancellation, approval, publication |
| Application | `application.py` | Dashboard, profile, reports, knowledge, notifications, settings |

## Authentication and errors

Protected operations use DevPilot access tokens issued by the application's
GitHub OAuth/session flow. A raw GitHub token is not the API bearer credential.
Ownership and permission checks are enforced by backend dependencies and
services, not by frontend visibility.

Errors use FastAPI/application exception responses. Clients must branch on HTTP
status and stable error codes where present rather than assuming one legacy JSON
shape. Preserve saved workflow/provider diagnostics, but never expose credentials
or private repository content.

## Mutation safety

Coding, workflow execution, report generation, knowledge ingestion, and
publication are explicit mutations. They must not be triggered by page
navigation or automatically replayed after network recovery. Coding requires an
approved plan and bounded source scope; GitHub publication requires its separate
human approval and explicit confirmation.
