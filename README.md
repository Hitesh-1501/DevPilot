<p align="center">
  <img src="frontend/src/assets/devpilot-logo.png" alt="DevPilot" width="360">
</p>

<h1 align="center">DevPilot</h1>

<p align="center">
  <strong>AI Engineering Execution Platform</strong><br>
  Plan before code, preserve evidence, and keep developers in control.
</p>

DevPilot is a college final-year project that explores a safer, engineering-first
approach to AI-assisted software development. It connects approved GitHub
repository context to issue analysis, implementation planning, reviewable code
proposals, controlled validation, documentation, reporting, and explicit human
publication approval.

DevPilot is not an autonomous code publisher. Plans and publication have separate
human approval gates, generated output is treated as untrusted, and navigation
never starts an agent or remote write.

## UI Preview

<table>
  <tr>
    <td width="50%" align="center">
      <a href="docs/assets/screenshots/current/dashboard.png">
        <img src="docs/assets/screenshots/current/dashboard.png" alt="DevPilot dashboard showing repository, issue, and workflow summaries" width="100%">
      </a>
      <br><sub><strong>Dashboard</strong> — repository, issue, and workflow evidence at a glance.</sub>
    </td>
    <td width="50%" align="center">
      <a href="docs/assets/screenshots/current/reports.png">
        <img src="docs/assets/screenshots/current/reports.png" alt="DevPilot reports screen showing persisted workflow metrics and history" width="100%">
      </a>
      <br><sub><strong>Reports</strong> — persisted workflow outcomes, validation status, and history.</sub>
    </td>
  </tr>
</table>

These are current authenticated application captures. More representative
screens are available in [Current UI Screenshots](#current-ui-screenshots).

## Project vision and objectives

The original vision for DevPilot is an **AI Engineering Execution Platform**:
an engineering-first assistant that helps developers move from a GitHub issue to
a reviewable, evidence-backed change while retaining human decision-making
authority. The project is intended for software developers, student teams, and
small engineering teams that need structured assistance without handing an AI
unrestricted control of their repositories.

The project objectives are to:

- unify repository understanding, issue analysis, planning, implementation,
  validation, documentation, and reporting in one traceable workflow;
- make AI output explainable through source evidence, persisted decisions,
  bounded task scope, and reviewable diffs;
- preserve developer control through separate plan and publication approvals;
- coordinate specialized agents without allowing an LLM to make authorization
  or publication decisions; and
- demonstrate a practical, secure multi-agent software-engineering system as a
  final-year academic project.

The [original Project Vision](docs/project/DevPilot_Project_Vision.pdf) describes
the proposed platform and academic goals. Some original goals remain subject to
the verification and policy limitations documented below; the
[Implemented capabilities](#implemented-capabilities) table describes what is
present in the current repository.

## Problem statement

AI coding tools often begin with code generation, while much of software
engineering happens before and after code is written: understanding an unfamiliar
repository, evaluating risk, coordinating dependent tasks, validating evidence,
reviewing changes, and documenting decisions.

That fragmentation forces developers to move context and evidence between tools,
repeat manual checks, and distinguish trustworthy engineering results from
plausible-looking generated output. DevPilot addresses this gap by treating code
generation as one controlled stage inside a broader persisted engineering
workflow.

## Implemented capabilities

| Area | Implemented behavior |
|---|---|
| Authentication | GitHub OAuth-backed DevPilot sessions, protected routes, expiry handling, account-isolated caches, and encrypted OAuth credential storage |
| Repository context | Authorized repository discovery, bounded search, issue synchronization, configured branch/source pinning, and public/private authorization boundaries |
| Analysis and planning | Structured issue analysis, versioned engineering plans, validated task graphs, source identity, and immutable human plan decisions |
| Workflow preparation | Bounded repository understanding, verified path evidence, task breakdown, dependency readiness, and deterministic coordination |
| Coding and inspection | Trusted source baselines, authorized file scope, substantive local proposals, unified patches, validation diagnostics, and reviewed non-code findings |
| Post-change stages | Deterministic impact evidence, explicit controlled-test execution or truthful `not run`, evidence-linked review, and publication documentation |
| Publication safety | Separate review and approval, exact evidence digest, explicit `PUBLISH` confirmation, permission revalidation, idempotency, and uncertain-outcome reconciliation |
| Reports | Versioned evidence-linked workflow reports with truthful pending, failed, cancelled, not-run, and published outcomes |
| Knowledge Base | Account/repository-scoped public solution knowledge, deterministic similar-issue matching, provenance, and explicit bounded reuse |
| Reliability and UI | Offline/session recovery, typed error states, responsive dark UI, keyboard/focus support, reduced motion, loading/empty/error/timeout states, and route-level code splitting |

Private Knowledge Base ingestion and reuse remain disabled until a retention and
deletion policy is explicitly approved. Live provider and remote-publication
acceptance are also still pending; see
[Known limitations and verification status](#known-limitations-and-verification-status).

## Engineering workflow

DevPilot connects the implemented capabilities through the following
human-controlled flow:

1. connect an authorized GitHub repository;
2. synchronize and select an issue;
3. create structured issue analysis and a versioned engineering plan;
4. review and approve the exact plan and pinned source revision;
5. prepare repository evidence, tasks, and dependency-aware coordination;
6. generate local, reviewable code proposals or inspection findings;
7. record bounded impact, testing, review, and documentation evidence;
8. separately review and explicitly approve publication; and
9. inspect versioned reports and eligible public-repository solution knowledge.

Navigation alone never starts an agent or remote write. Unavailable runners,
blocked stages, failed providers, and tests that were not run remain visible as
such instead of being represented as successful execution.

## Architecture

DevPilot uses a hybrid persisted orchestration model. LangGraph prepares an
approved plan through repository understanding, task breakdown, and coordination.
FastAPI services own coding, downstream agents, reporting, and publication using
persisted transitions and durable execution attempts. Authorization and approval
decisions are never delegated to an LLM.

```mermaid
flowchart TB
    UI[React + TypeScript + Vite] -->|REST / session| API[FastAPI API]
    API --> AUTH[Auth, ownership and approval guards]
    API --> SVC[Business services]
    SVC --> REPO[Repository layer + SQLAlchemy]
    REPO --> PG[(PostgreSQL)]
    SVC --> REDIS[(Redis)]

    SVC --> PREP[LangGraph preparation boundary]
    PREP --> RU[Repository understanding]
    RU --> TASKS[Task breakdown]
    TASKS --> COORD[Coordinator]

    SVC --> EXEC[Persisted execution attempts]
    EXEC --> CODE[Coding / inspection]
    CODE --> POST[Impact, testing, review, documentation]
    POST --> REPORT[Versioned reports]
    REPORT --> KB[Public reviewed solution knowledge]

    SVC -->|bounded provider request| GEMINI[Gemini provider]
    SVC -->|authorized reads| GH[GitHub REST API]
    SVC -->|separate human approval + explicit confirmation| PUB[GitHub publication boundary]
    PUB --> GH
```

More detail:

- [Architecture](docs/architecture/README.md)
- [AI orchestration and evidence](docs/ai/README.md)
- [API guide](docs/api/README.md)
- [Database guide](docs/database/README.md)

## Technology stack

- **Frontend:** React, TypeScript, Vite, React Router, TanStack Query, Zustand,
  Axios, React Hook Form, Zod, Lucide icons, and scoped CSS design tokens
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL,
  Psycopg/Asyncpg, and Redis
- **AI:** LangGraph, bounded specialized agents, Google GenAI, structured output
  validation, deterministic mocks, and controlled Docker runner contracts
- **GitHub:** OAuth, REST API integration, encrypted credential storage, source
  revision pinning, and separately approved publication
- **Quality:** Pytest, Node's test runner, ESLint, TypeScript, Vite production
  builds, migration checks, and deterministic provider fixtures

## Repository structure

| Path | Purpose |
|---|---|
| [`frontend/src`](frontend/src) | React routes, feature modules, shared shell, state, and UI styles |
| [`backend/app`](backend/app) | FastAPI routers, services, repositories, models, schemas, and security boundaries |
| [`backend/alembic`](backend/alembic) | Ordered PostgreSQL migration history |
| [`ai`](ai) | Agents, graph preparation, prompts, validation, controlled execution, and reporting |
| [`github`](github) | GitHub clients, repository/issue reads, and publication boundaries |
| [`shared`](shared) | Cross-layer contracts and shared utilities |
| [`backend/app/tests`](backend/app/tests) | Authoritative backend, API, workflow, and AI regression suite |
| [`docs`](docs) | Architecture, developer guidance, final-year report, and historical verification evidence |

## Local development

### Prerequisites

- Git
- Docker Desktop or compatible Docker Engine with Compose
- Python compatible with [`backend/requirements.txt`](backend/requirements.txt)
- Node.js and npm compatible with [`frontend/package-lock.json`](frontend/package-lock.json)
- A GitHub OAuth app for authenticated repository use
- A supported Gemini API key only when an explicitly authorized live AI call is
  required

### 1. Clone and configure

```powershell
git clone https://github.com/Hitesh-1501/DevPilot.git
Set-Location DevPilot

Copy-Item .env.example .env
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

Set the local PostgreSQL values in the root `.env`, then make
`backend/.env`'s `DATABASE_URL` use the same database credentials and port.
Replace every placeholder secret. Never commit any `.env` file.

For OAuth-backed use, configure:

- `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET`;
- backend callback `http://localhost:8000/api/v1/auth/github/callback`;
- frontend handoff `http://localhost:5173/auth/github/callback`;
- a URL-safe base64-encoded 32-byte AES-GCM key in
  `GITHUB_TOKEN_ENCRYPTION_KEYS` and its ID in
  `GITHUB_TOKEN_ACTIVE_KEY_ID`.

The login screen explicitly discloses and requests
`GITHUB_PRIVATE_OAUTH_SCOPES` (`read:user,user:email,repo`) so a newly connected
account can discover both public and private repositories. GitHub's classic
`repo` scope is broad; DevPilot still enforces repository permissions and keeps
publication behind separate human approval plus the explicit `PUBLISH`
confirmation. The authenticated repository-access screen retains the same
authorization action as a recovery path for older identity-only connections.

### 2. Start PostgreSQL and Redis

```powershell
docker compose up -d postgres redis
docker compose ps
```

PostgreSQL is exposed locally on port `5433`; Redis uses port `6379`.

### 3. Install dependencies and migrate

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt

Set-Location frontend
npm.cmd ci
Set-Location ..

backend/.venv/Scripts/python.exe -m alembic -c backend/alembic.ini upgrade head
```

### 4. Run the application

Use separate terminals from the repository root:

```powershell
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir backend --reload
```

```powershell
Set-Location frontend
npm.cmd run dev
```

- Frontend: `http://localhost:5173`
- API docs: `http://localhost:8000/docs`
- API liveness: `http://localhost:8000/api/v1/health`

The health endpoint proves FastAPI liveness only; it does not currently prove
PostgreSQL or Redis readiness.

## Safe testing

Frontend checks run from `frontend/`:

```powershell
npm.cmd test
npm.cmd run build
npm.cmd run lint
```

Read-only deterministic AI checks run from the repository root:

```powershell
$env:PYTHONPATH = "$PWD;$PWD/backend"
backend/.venv/Scripts/python.exe -m pytest backend/app/tests/ai --confcutdir=backend/app/tests/ai -q
```

The authoritative persisted suite is `backend/app/tests`. It creates and migrates
a PostgreSQL database whose name must end in `_test`, and it requires an isolated
Redis database. Inspect [`backend/app/tests/conftest.py`](backend/app/tests/conftest.py)
before running it. Never point tests at development or production data.

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://postgres:local-password@localhost:5433/devpilot_acceptance_test"
$env:TEST_REDIS_URL = "redis://localhost:6379/15"
$env:PYTHONPATH = "$PWD;$PWD/backend"
backend/.venv/Scripts/python.exe -m pytest backend/app/tests -m "not live_github and not docker_runner" -q
```

At the current baseline this backend command collects **809 tests**: 766 pass,
24 are skipped by their explicit conditions, and 19 Docker/live-provider tests
are deselected by the marker expression. A plain `pytest` from the repository
root is not the authoritative command: it also discovers the small legacy
`tests/` tree and can therefore report a different total.

To run the guarded backend suite, the legacy repository contract checks, and all
frontend checks with one command:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/verify-all.ps1
```

If VS Code underlines `pydantic` or `pydantic_settings` in `config.py`, select
`backend/.venv/Scripts/python.exe` as the Python interpreter. If that environment
is incomplete, rebuild it rather than installing packages into an unrelated
global interpreter:

```powershell
python -m venv --clear backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
backend/.venv/Scripts/python.exe -m pip check
```

The `live_github` and `docker_runner` markers are opt-in. Do not run generated
code on the host, use live provider calls in normal regression tests, or enable
remote GitHub writes merely to obtain a green test result.

### Teammate checkout shows an old UI

First prove that VS Code and the running Vite process use the same current
`develop` checkout:

```powershell
git fetch origin
git switch develop
git pull --ff-only origin develop
git status --short
git rev-parse HEAD
git rev-parse origin/develop

Set-Location frontend
npm.cmd ci
npm.cmd run dev -- --force
```

The two revisions must match and `git status --short` should be empty before
comparing screens. Stop any older Vite process, use the URL printed by the new
process, and perform one browser hard refresh. DevPilot does not register a
service worker, so an old interface after these checks normally means the wrong
branch/worktree or an older still-running Vite/preview process—not a hidden UI
cache committed by this repository.

## Current UI Screenshots

The following images are real captures of the current authenticated DevPilot UI.
They are stored in [`docs/assets/screenshots/current`](docs/assets/screenshots/current)
so the gallery renders directly on GitHub. Click any screenshot to open the
full-resolution image.

### Dashboard

<p align="center">
  <a href="docs/assets/screenshots/current/dashboard.png">
    <img src="docs/assets/screenshots/current/dashboard.png" alt="Current DevPilot dashboard" width="92%">
  </a>
  <br><sub>Repository totals, synchronized issues, recent workflow states, and common engineering actions.</sub>
</p>

### Repositories and Reports

<table>
  <tr>
    <td width="50%" align="center">
      <a href="docs/assets/screenshots/current/repositories.png">
        <img src="docs/assets/screenshots/current/repositories.png" alt="Current DevPilot repositories screen" width="100%">
      </a>
      <br><sub><strong>Repositories</strong> — authorized repository discovery, filtering, branch context, and navigation.</sub>
    </td>
    <td width="50%" align="center">
      <a href="docs/assets/screenshots/current/reports.png">
        <img src="docs/assets/screenshots/current/reports.png" alt="Current DevPilot reports screen" width="100%">
      </a>
      <br><sub><strong>Reports</strong> — saved workflow metrics, stage distribution, filters, and evidence-linked history.</sub>
    </td>
  </tr>
</table>

### Settings

<p align="center">
  <a href="docs/assets/screenshots/current/settings.png">
    <img src="docs/assets/screenshots/current/settings.png" alt="Current DevPilot settings screen" width="92%">
  </a>
  <br><sub>Account identity, GitHub connection, AI provider, repository configuration, notifications, and appearance.</sub>
</p>

Additional current screens—such as AI Analysis, Engineering Plan, Coding Agent,
Diff Viewer, Notifications, Profile, and Knowledge Base—will be added only when
equivalent verified captures are available. Historical sprint screenshots remain
in their audit folders and are not presented here as current release UI.

## Known limitations and verification status

The implemented deterministic and persisted scope has broad automated coverage,
but DevPilot is **not claimed production-ready**.

| Gate | Current status |
|---|---|
| Frontend contract suite, build, and lint | PASS — latest E2 run: 198 tests |
| Deterministic/persisted backend and workflow suites | PASS in the D1–D3 audit evidence |
| Migration chain and single Alembic head | PASS in D1–D3 evidence; E2 rerun blocked by the incomplete checked-in virtual environment |
| Authenticated 1440/1024/768/390 browser acceptance | BLOCKED / pending |
| Live Gemini acceptance | NOT RUN without explicit paid-provider authorization |
| Live GitHub publication and uncertain-write reconciliation | NOT RUN; mocks only |
| Heavy Java/Kotlin and remaining real Docker runner acceptance | DEFERRED for the 8 GB development machine |
| Private Knowledge Base retention/ingestion/reuse | BLOCKED pending policy approval |
| Python dependency vulnerability database scan | BLOCKED because `pip-audit` is unavailable in the isolated environment |
| Dependency readiness health endpoint | NOT IMPLEMENTED; current health route is liveness only |

Read the [final release-readiness checklist](docs/sprint/final-stabilization/FINAL_RELEASE_READINESS_CHECKLIST.md)
before any public deployment or live demonstration.

Future work is intentionally bounded to the unresolved verification and policy
items above: authenticated multi-viewport browser acceptance, explicitly
authorized live-provider and GitHub-publication checks, remaining resource-heavy
runner verification, private Knowledge Base retention policy, and dependency
readiness reporting. These are not presented as completed features.

## Demonstration

Use the [final demonstration guide](docs/sprint/final-stabilization/FINAL_DEMO_GUIDE.md)
for a safe college presentation. It distinguishes persisted fixture-backed
evidence from live OAuth/provider behavior and stops before any real GitHub
publication unless separately authorized.

## Documentation

- [Project Vision](docs/project/DevPilot_Project_Vision.pdf)
- [Final-Year Project Report (2026–2027)](docs/report/final/DevPilot_Final_Year_Project_Report_2026-2027.pdf)
- [System Architecture](docs/architecture/README.md)
- [Developer and Installation Guide](docs/developer-guide/README.md)
- [Technical Documentation Index](docs/README.md)
- [API Guide](docs/api/README.md)
- [Database Guide](docs/database/README.md)
- [AI Orchestration and Evidence](docs/ai/README.md)

## Academic context

DevPilot was developed as a final-year software engineering project. Its focus is
not just AI-generated code, but the architecture and safety of a complete,
evidence-backed engineering workflow: plan before code, validate before trust,
and require human approval before external change.

## License

DevPilot is available under the [MIT License](LICENSE).
