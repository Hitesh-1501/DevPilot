# DevPilot Technical Architecture Guide

## 1. High-level architecture

```mermaid
flowchart TB
  B[Browser: React + TypeScript] -->|HTTPS REST/JWT| F[FastAPI]
  F --> AU[Authentication and ownership guards]
  F --> SV[Domain services]
  SV --> RP[Repository layer]
  RP --> DB[(PostgreSQL)]
  SV --> RD[(Redis)]
  SV --> LG[LangGraph preparation]
  SV --> AI[LLM client]
  AI --> GM[Gemini / deterministic mock]
  SV --> GC[GitHub clients]
  GC --> GH[GitHub REST API]
  SV --> DR[Controlled Docker runners]
```

## 2. Frontend architecture

```mermaid
flowchart LR
  RR[React Router] --> PS[ProtectedAppShell]
  PS --> AL[AppLayout]
  AL --> P[Lazy page]
  P --> Q[TanStack Query]
  P --> Z[Zustand auth/local state]
  Q --> AX[Typed Axios clients]
  AX --> API[FastAPI]
```

`App.tsx` declares public, onboarding, and protected routes. Twenty-three unique
page components cover 26 patterns. One protected shell owns session/connectivity
validation. Route-level `lazy`/`Suspense` reduces initial JavaScript; the recorded
D3 build measured 353.80 kB initial JS. TanStack Query handles server cache,
invalidation and read retries. Zustand handles authentication/account state.
Identity changes clear account-scoped data. Shared CSS tokens supply the dark
theme, status colors, focus indicators, responsiveness, and reduced motion.

## 3. Frontend-to-backend request flow

```mermaid
sequenceDiagram
  participant U as User
  participant P as React page
  participant Q as Query/API hook
  participant A as Authenticated Axios
  participant F as FastAPI
  participant S as Service
  participant D as PostgreSQL
  U->>P: explicit action
  P->>Q: validate local input
  Q->>A: request + access token/idempotency
  A->>F: REST request
  F->>F: authenticate + ownership
  F->>S: typed command/query
  S->>D: bounded transaction
  D-->>S: persisted result
  S-->>F: domain result
  F-->>A: typed response/error
  A-->>Q: classified state
  Q-->>P: invalidate/update exact keys
  P-->>U: loading/success/error/retry
```

## 4. Backend layering

- **Routers:** HTTP parsing, dependencies, response schemas and safe error mapping
  under `backend/app/api/v1/`.
- **Services:** workflow rules, authorization-aware domain operations,
  transactions and provider coordination in `backend/app/services/`.
- **Repositories:** SQLAlchemy queries, locking, ownership filters and pagination
  in `backend/app/repositories/`.
- **Models/schemas:** persistence in `backend/app/models/`; Pydantic API contracts
  in `backend/app/schemas/`.
- **Core:** configuration, JWT/security, database, error handling and logging.

Long provider/runner work does not hold a workflow-row lock. A durable attempt is
claimed and committed, external work occurs, and the row is reacquired for
compare-and-save. This enables cancellation, lease recovery and late-result
protection.

## 5. AI orchestration

```mermaid
stateDiagram-v2
  [*] --> ApprovedPlan
  ApprovedPlan --> RepositoryUnderstanding
  RepositoryUnderstanding --> TaskBreakdown
  TaskBreakdown --> Coordinator
  Coordinator --> CodingOrInspection: explicit eligible task action
  CodingOrInspection --> Coordinator: next dependency unlocks
  CodingOrInspection --> Impact: all required outcomes complete
  Impact --> Testing
  Testing --> Review
  Review --> Documentation: success
  Review --> Blocked: failure
  Documentation --> PublicationReview
  PublicationReview --> Approved: human decision
  Approved --> Published: typed PUBLISH + confirmation
  Published --> Report
  Report --> Knowledge: eligible reviewed public evidence
```

LangGraph owns the first three preparation transitions. Service-owned lifecycle
code owns task and downstream transitions. State is persisted; UI selection does
not alter execution.

## 6. GitHub integration flow

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as Auth API
  participant R as Redis
  participant G as GitHub OAuth/API
  participant D as PostgreSQL
  B->>A: start OAuth
  A->>R: store browser-bound one-time state
  A-->>B: redirect to GitHub
  B->>G: authorize requested scope
  G->>A: callback code + state
  A->>R: atomically consume state
  A->>G: exchange code
  A->>D: encrypt/store account token metadata
  A-->>B: short-lived handoff
  B->>A: exchange handoff for DevPilot session
```

Repository reads use the connected account and ownership association. Private
repository authorization is explicit; read permission does not imply write.
Source branch/SHA is pinned. Publication rechecks current repository access,
write permission, branch protection, target identity and approval digest.

## 7. Publication approval flow

```mermaid
flowchart LR
  V[Validated proposals + reviewed findings] --> S[Proposal snapshot/digest]
  S --> R[Human review decision]
  R --> D[Documentation draft]
  D --> P[Prepare publication]
  P --> A[Separate approval]
  A --> C[Type PUBLISH + confirmation]
  C --> X[Recheck permission/source/digest]
  X --> W[Commit/PR write]
  W -->|uncertain response| Q[Reconciliation required]
  Q --> X
  W -->|verified| U[Persist PR result/event]
```

No LLM can approve publication. Duplicate/ambiguous writes are not automatically
retried. A commit-succeeded/PR-failed state preserves commit evidence and rechecks
permission before a PR-only resume.

## 8. Authentication and recovery

```mermaid
stateDiagram-v2
  [*] --> Authenticated
  Authenticated --> Offline: connectivity evidence
  Offline --> Reconnecting: network returns
  Reconnecting --> Authenticated: /auth/me valid
  Reconnecting --> SessionExpired: 401/invalid session
  Authenticated --> SessionExpired: refresh rejected
  SessionExpired --> Login
```

Temporary network loss does not log out the user. Offline state blocks protected
interaction and preserves local input. On recovery the application validates the
backend and session before restoring content. Unsafe mutations are not replayed.

## 9. Database entity relationships

```mermaid
erDiagram
  USER ||--o{ USER_SESSION : owns
  USER ||--o| GITHUB_ACCOUNT : connects
  GITHUB_ACCOUNT ||--o{ REPOSITORY : authorizes
  REPOSITORY ||--o| PROJECT_CONFIGURATION : configures
  REPOSITORY ||--o{ ISSUE : contains
  REPOSITORY ||--o{ PRIVATE_AI_AUTHORIZATION : permits
  ISSUE ||--o{ ISSUE_ANALYSIS : analyzed_as
  ISSUE ||--o{ ENGINEERING_PLAN : planned_as
  ENGINEERING_PLAN ||--o{ ENGINEERING_PLAN_DECISION : decided_by
  ENGINEERING_PLAN ||--o{ WORKFLOW_RUN : starts
  WORKFLOW_RUN ||--o{ WORKFLOW_EXECUTION_ATTEMPT : claims
  WORKFLOW_RUN ||--o{ WORKFLOW_EVENT : records
  WORKFLOW_RUN ||--o{ WORKFLOW_REVIEW_DECISION : reviews
  WORKFLOW_RUN ||--o{ WORKFLOW_DOCUMENTATION_DRAFT : documents
  WORKFLOW_RUN ||--o| WORKFLOW_PUBLICATION : publishes
  WORKFLOW_RUN ||--o{ WORKFLOW_REPORT_ARTIFACT : reports
  WORKFLOW_REPORT_ARTIFACT ||--o{ SOLUTION_KNOWLEDGE : contributes
  USER ||--o{ NOTIFICATION : receives
  USER ||--o{ PROFILE_ANALYTICS_SNAPSHOT : caches
```

JSONB holds structured evidence snapshots where a normalized table would not
improve ownership or query guarantees. Foreign keys and ownership filters bind
records. Digest fields detect stale plan/proposal/finding/report evidence.

## 10. API inventory

The recorded D1 OpenAPI build contains 56 paths and 65 operations. Runtime import
could not be repeated in the current checked-in environment because its FastAPI
installation is incomplete; the inventory below covers the 61 explicit
`@router`/`@app` operations declared by the active source. The larger recorded
OpenAPI operation count includes framework/generated registrations.

| Group | Authentication and validation | Common safe errors | Source owner |
|---|---|---|---|
| Auth | public OAuth starts/callback plus session-authenticated `me/logout`; one-time state/handoff and token validation | invalid/replayed state, expired session, provider denial | `backend/app/api/v1/auth.py` and auth/session/OAuth services |
| GitHub | authenticated account and repository ownership; scopes, permissions, branch and configuration validation | reconnect/migration required, 403, 404, 429, timeout/upstream unavailable | `backend/app/api/v1/github.py` and GitHub services |
| Issues/plans | authenticated owned repository/issue; source identity, disclosure, schema and approval validation | stale/missing evidence, disclosure required, source unavailable, invalid plan decision | `backend/app/api/v1/issues.py` and analysis/plan services |
| Workflows/publication | run ownership, exact approved plan/source/task, attempt eligibility and publication digest/permission | dependency blocked, duplicate attempt, stale approval, cancellation, reconciliation required | `backend/app/api/v1/workflows.py` and workflow/publication services |
| Application | authenticated account-scoped bounded reads; report/knowledge eligibility for mutations | unauthorized, artifact absent/stale, private policy required, timeout | `backend/app/api/v1/application.py` and application/reporting/knowledge services |

### Authentication (`/api/v1/auth`)

| Method | Path | Purpose |
|---|---|---|
| GET | `/me` | current user/session |
| POST | `/refresh` | rotate/refresh DevPilot token |
| POST | `/logout` | revoke current session |
| GET | `/github` | begin standard OAuth |
| POST | `/github/private` | begin explicit private authorization |
| GET | `/github/connection` | connected account/scope status |
| GET | `/github/callback` | provider callback |
| POST | `/github/exchange` | exchange one-time handoff |

### GitHub repositories (`/api/v1/github`)

| Method | Path |
|---|---|
| POST | `/repositories/sync` |
| GET | `/repositories` |
| GET | `/repositories/{repository_id}` |
| GET | `/repositories/{repository_id}/branches` |
| GET | `/repositories/{repository_id}/permissions` |
| GET | `/repositories/{repository_id}/configuration` |
| POST | `/repositories/{repository_id}/configuration/validate` |
| POST | `/repositories/{repository_id}/configuration` |

### Issues, analysis, plans (`/api/v1`)

| Method | Path |
|---|---|
| GET | `/issues` |
| POST | `/repositories/{repository_id}/issues/sync` |
| GET | `/repositories/{repository_id}/issues` |
| GET | `/repositories/{repository_id}/issues/{issue_number}` |
| GET | `/repositories/{repository_id}/issues/{issue_number}/comments` |
| POST/GET | `/repositories/{repository_id}/ai-disclosure` |
| GET | `/repositories/{repository_id}/issues/{issue_number}/similar-solutions` |
| POST | `/repositories/{repository_id}/issues/{issue_number}/reusable-context` |
| POST | `/repositories/{repository_id}/issues/{issue_number}/analyze` |
| GET | `/repositories/{repository_id}/issues/{issue_number}/analysis` |
| GET | `/repositories/{repository_id}/issues/{issue_number}/analyses` |
| POST/GET | `/repositories/{repository_id}/issues/{issue_number}/engineering-plan` |
| GET | `/repositories/{repository_id}/issues/{issue_number}/engineering-plans` |
| POST | `/repositories/{repository_id}/issues/{issue_number}/engineering-plan/{plan_id}/approve` |
| POST | `/repositories/{repository_id}/issues/{issue_number}/engineering-plan/{plan_id}/reject` |

### Workflows/publication (`/api/v1/workflows`)

| Method | Path |
|---|---|
| POST/GET | `` (start/list) |
| GET | `/{run_id}` |
| POST | `/{run_id}/scope-revision` |
| POST | `/{run_id}/cancel` |
| POST | `/{run_id}/tasks/{task_id}/execute` |
| POST | `/{run_id}/tasks/{task_id}/review-findings` |
| POST | `/{run_id}/post-change` |
| GET | `/{run_id}/publication` |
| PUT | `/{run_id}/publication/review` |
| PUT | `/{run_id}/publication/documentation` |
| POST | `/{run_id}/publication/prepare` |
| POST | `/{run_id}/publication/approve` |
| POST | `/{run_id}/publication/execute` |
| POST | `/{run_id}/publication/reconcile` |

### Application

`GET /dashboard`, `GET /profile/analytics`, `GET /reports`, `POST/GET
/reports/{run_id}/artifact`, `POST /reports/{run_id}/knowledge`, `GET
/knowledge`, `GET /notifications`, `POST /notifications/{id}/read`, `POST
/notifications/read-all`, `GET /settings`, and `GET /health` support application
views. All account data routes require authentication/ownership; mutation routes
add domain validation and duplicate protection.

## 11. Configuration and deployment boundary

Environment configuration covers database/Redis, JWT, OAuth, AES-GCM key ring,
provider/model, allowed origins, and runner policy. Production settings fail
closed for unsafe secrets/debug/origins. Alembic manages schema upgrades. The
health endpoint is currently liveness only; dependency readiness and production
deployment smoke remain unverified.

