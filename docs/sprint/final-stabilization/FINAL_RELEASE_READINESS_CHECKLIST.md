# DevPilot Final Release Readiness Checklist

## Overall decision

**PARTIAL — suitable for a controlled fixture-backed college demonstration; not
accepted for production release.**

Status meanings:

- **PASS:** executed evidence passed for the stated scope.
- **PARTIAL:** implementation passed a bounded scope but live/policy evidence is
  outstanding.
- **NOT RUN:** the check was not executed.
- **BLOCKED:** a required prerequisite is unavailable or unapproved.

## Product and architecture

| Check | Status | Evidence / remaining work |
|---|---|---|
| Active architecture documented | PASS | Hybrid LangGraph preparation + service-owned execution is documented |
| Core workflow contracts | PASS | D1 deterministic/persisted audit |
| Ownership, source SHA, task and proposal binding | PASS | D1–D3 security and persistence evidence |
| Separate plan and publication approvals | PASS | Deterministic backend/frontend regressions |
| Durable attempts, cancellation and replay protection | PASS | Persisted workflow recovery tests |
| Reports and public Knowledge Base provenance | PASS | Day 15–18 and D1 evidence |
| Private Knowledge Base policy | BLOCKED | Retention/deletion policy is not approved; ingestion/reuse must remain disabled |

## Automated verification

| Check | Status | Latest recorded evidence |
|---|---|---|
| Frontend contract tests | PASS | E1: 198 passed, 0 failed |
| Frontend production build | PASS | E1: 2,096 modules transformed |
| ESLint | PASS | E1 |
| Deterministic persisted backend suite | PASS | D3: 766 passed, 24 skipped, 19 deselected |
| Python compilation | PASS | D3 |
| Alembic head | PASS | D3: one head `e8f9a0b1c2d3` |
| Offline npm advisory check | PARTIAL | D3: 0 known vulnerabilities in local advisory cache only |
| Python dependency advisory scan | BLOCKED | `pip-audit` unavailable in the isolated project environment |

Skipped, deselected, cache-only, and mocked checks are not treated as live passes.

## Browser and accessibility

| Check | Status | Required evidence |
|---|---|---|
| Authenticated 1440/1024/768/390 acceptance | BLOCKED | Reachable browser, deterministic backend/session, sanitized screenshots |
| Search/dropdown/long-content visual review | BLOCKED | E1 matrix |
| Keyboard and focus in rendered application | BLOCKED | Real browser interaction and accessibility tree |
| Offline/reconnecting/session-expired rendering | PARTIAL | Deterministic contracts pass; physical browser disconnect pending |
| Publication dialog browser flow | BLOCKED | Mocked responses, focus trap/restoration, no remote write |

## External integrations

| Check | Status | Constraint |
|---|---|---|
| Live GitHub OAuth/public discovery | NOT RUN for final stabilization | Use a designated disposable account/repository |
| Live private repository/org policy | NOT RUN | Separate authorization and no personal private source |
| Live GitHub publication/reconciliation | NOT RUN | Exact repository and remote writes require separate approval |
| Live Gemini analysis/review | NOT RUN | Paid provider call requires explicit authorization |
| Deterministic mocked providers | PASS | Existing regression suites |

## Test execution infrastructure

| Check | Status | Constraint |
|---|---|---|
| Controlled runner contracts and persisted evidence | PASS | Deterministic scope |
| Seven-language real Docker evidence | PASS in Day 13 evidence | Historical acceptance retained |
| Java and Kotlin/JVM immutable runner acceptance | DEFERRED | 8 GB development-machine decision |
| Full nine-language mixed workflow | DEFERRED | Requires approved immutable images/resources |
| Generated code on host | PROHIBITED | Must remain inside an approved controlled runner |

## Configuration and deployment

| Check | Status | Notes |
|---|---|---|
| Development environment examples | PASS | Root Compose plus backend/frontend examples documented |
| Production fail-closed configuration validation | PASS | D3 settings regressions |
| OAuth token encryption and key rotation contract | PASS | AES-GCM key ring and active key required |
| Migration instructions | PASS | Alembic command documented |
| Health endpoint | PARTIAL | `/api/v1/health` proves liveness only, not PostgreSQL/Redis readiness |
| Production deployment smoke test | NOT RUN | No deployment authorized |
| Secrets and private content review | PASS for tracked-file check | Repeat before any public push |

## Documentation and demonstration

- [x] Professional root README reflects active implementation.
- [x] Architecture diagram reflects the hybrid persisted workflow.
- [x] Safe local setup and test boundaries are documented.
- [x] Fixture-backed versus live demonstration claims are separated.
- [x] Current screenshot absence is explicit; no obsolete UI is presented as
      current.
- [x] Final demo guide stops before remote publication.
- [ ] Capture current sanitized multi-viewport screenshots.
- [ ] Re-run all release checks in a rebuilt isolated backend environment.
- [ ] Obtain policy approval before enabling private knowledge.

## Release gate

Do not create a production release until all P0/P1 safety checks remain green and
the browser, live integration, dependency scan, readiness, Docker, and private
policy items required by the intended deployment are resolved. Current status is
**PARTIAL**, not production-ready.

