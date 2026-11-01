# Day 14 Batch C — Private Workflow Audit

Date: 2026-10-30  
Branch: `codex/day-14-private-repository-support`  
Baseline HEAD: `9c56186 secure private repository OAuth and discovery`

## Verdict

**IMPLEMENTED — PERSISTED AND BROWSER VERIFICATION PENDING.** The private AI
submission gate, account/repository authorization boundary, revocation gates,
bounded error mapping, provenance schema, and disclosure UI are implemented.
The disposable PostgreSQL/API migration acceptance and authenticated browser
acceptance could not be executed in this environment. No live GitHub or AI
provider call was made.

## Controls implemented

- `PrivateRepositoryAccessService` resolves the current user's GitHub account
  before returning an owned repository. A foreign repository ID receives one
  non-enumerating denial before any caller can construct a GitHub client.
- New remote actions require an available repository. Private remote actions
  additionally require the saved `repo` grant and `private_authorized` account
  state. Historical owned records remain readable after revocation.
- Issue sync, live comments, analysis/source pinning, planning, workflow start,
  coding task execution, inspection retries and post-change execution use the
  strengthened boundary. Approved plan/source identity behavior is unchanged.
- Private analysis using an external configured provider requires a persisted, explicit authorization bound to the
  DevPilot user, GitHub account, repository and configured provider. A record
  cannot be reused across accounts or repositories.
- Planning and workflow start require the authorization bound to their source
  analysis. Legacy private analyses without provenance fail closed and require
  a new authorized analysis; public repositories do not gain a new gate.
- GitHub authentication, permission/not-found, rate-limit, connection and
  provider failures are mapped to bounded reason codes. Raw response bodies,
  issue bodies, comments, excerpts and credentials are not copied into errors.
- Private authorization/revocation during live comment retrieval is terminal;
  it is not treated as an optional-comment failure.

## Disclosure and provenance contract

When an external provider is configured, the AI Analysis screen displays its identifier and these
possible categories before first private submission: issue title/body, issue
comments, repository metadata, repository paths/authorized excerpts, and saved
analysis/plan evidence. The affirmative action is explicit and duplicate-safe.
Navigation and rendering do not invoke an AI provider. The deterministic local
mock is labelled as non-external and does not create a false disclosure gate.

`private_ai_data_authorizations` stores only IDs, repository visibility,
provider identifier, category names, action and timestamp. `issue_analyses`
stores the authorization reference alongside its existing pinned source SHA.
No prompt, issue body, comment, source excerpt, token or provider response is
duplicated into the provenance record.

Migration: `f3a4b5c6d7e8_private_ai_data_authorization.py` follows the verified
Batch B revision. It is nullable for historical compatibility and has a
non-destructive downgrade. It was inspected and Python-compiled but was not
applied because a positively isolated PostgreSQL `_test` database was not
available to this executor.

## Verification executed

| Check | Result |
|---|---|
| Backend/app/Alembic Python compilation | PASS |
| FastAPI issue/workflow route import | PASS (15 routes each) |
| Alembic graph | PASS — one head: `f3a4b5c6d7e8` |
| Frontend TypeScript/Vite production build | PASS; existing chunk-size warning only |
| Frontend ESLint | PASS |
| `git diff --check` | PASS |
| Focused private workflow pytest | BLOCKED — checked-in backend venv contains an incomplete `pytest` package; the older complete test venv reached the known Windows async initialization hang without collecting output and was interrupted |
| Migration upgrade/downgrade/re-upgrade | BLOCKED — no approved isolated PostgreSQL `_test` identity established |
| Persisted two-account API isolation | BLOCKED with database prerequisite |
| Authenticated 1440/1024/768/390 browser acceptance | NOT RUN |
| Live private OAuth/GitHub/provider calls | NOT RUN by requirement |

## Files changed

- Backend: issue/workflow routes, private repository access service, private AI
  authorization model/repository/service/schema, analysis provenance binding,
  Alembic revision, focused deterministic test module.
- Frontend: analysis API, AI Analysis disclosure state/UI, scoped responsive CSS.
- Documentation: this audit, data-boundary matrix, remaining verification and
  status updates to the Day 14 plan/risk/access records.

## Remaining blockers and limitations

- GitHub classic OAuth cannot independently prove issues-enabled from generic
  repository pull permission. The live issue request is the authoritative
  capability check; generic 404 remains deliberately non-enumerating.
- Organization approval/SSO state remains unknown until GitHub supplies usable
  evidence; the application does not infer it from omission/404.
- The model/version label identifies configuration only and makes no provider
  retention, confidentiality or training claim.
- Retention/deletion policy and private publication diagnostics remain separate
  decisions (Batch D/E); this batch did not modify publication safeguards.

