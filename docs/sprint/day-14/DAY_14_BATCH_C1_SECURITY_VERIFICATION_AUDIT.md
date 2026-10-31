# Day 14 Batch C.1 — Private Workflow Security Verification Audit

Date: 2026-10-30  
Branch: `codex/day-14-private-repository-support`  
Verdict: **PASS for deterministic and persisted Batch C.1 acceptance; live private GitHub and authenticated browser acceptance remain NOT RUN.**

## Scope and environment

This pass verified and stabilized the existing Batch C implementation only. It
did not add product capability, call GitHub or Gemini, publish changes, or touch
the development database.

- PostgreSQL: dedicated container `devpilot-day14-c1-postgres`, port `55433`,
  database `devpilot_day14_c1_test`.
- Redis: dedicated container `devpilot-day14-c1-redis`, port `56380`, database
  `15`.
- Database identity was checked before mutation.
- Existing application PostgreSQL/Redis containers were not used or modified.
- AI and GitHub behavior was exercised through deterministic mocks only.

## Reproduced defects and corrections

### C1-001 — workflow endpoints lost the authorized GitHub account

`review_inspection_findings` and `run_post_change_agents` discarded the account
returned by `_get_owned_repository` and then referenced an undefined `account`.
The affected paths returned HTTP 500 before their repository-access checks or
services could run. Both endpoints now retain the owned account and pass it to
the availability/scope guard and workflow service.

### C1-002 — private authorization UI accepted stale/duplicate responses

`AIAnalysisPage` guarded analysis and planning mutations but not the private-data
authorization mutation. Two rapid clicks could submit twice, and a late response
from repository A could update the screen after navigation to repository B.
The action now has a synchronous in-flight guard, captures the request context,
ignores late success/failure responses, resets disclosure state on route changes,
and never starts analysis during navigation.

### C1-003 — pre-Day-14 fixtures bypassed new safety prerequisites

Several general public-flow API fixtures labelled repositories private without
`repo` scope, encrypted client construction, or pinned source evidence. They
therefore failed at the newly correct security gates instead of testing their
intended public plan/workflow behavior. General fixtures are now public and use
deterministic pinned source/tree/client mocks. Dedicated private tests continue
to exercise private authorization and access denial.

## Security verification

| Requirement | Evidence | Result |
|---|---|---|
| Disclosure before external provider use | Persisted API test returns 428 before issue/provider lookup when authorization is absent | PASS |
| Authorization provenance | One saved record binds user, GitHub account, repository, visibility, provider and data categories | PASS |
| Duplicate acceptance | Repeated acceptance returns the same authorization ID and leaves exactly one row | PASS |
| Foreign authorization rejection | Account A cannot use account B's authorization; API returns `PRIVATE_AI_AUTHORIZATION_INVALID` | PASS |
| Cross-account repository isolation | Account A cannot read account B's disclosure endpoint; response does not contain B's repository identity | PASS |
| Revoked/missing private scope | Private access service rejects missing `repo`/private authorization before client construction | PASS |
| Historical owner reads | Owned unavailable history remains readable without authorizing new remote work | PASS (deterministic service contract) |
| Pinned source/approved-plan integrity | Source identity and workflow/API regression suites pass | PASS |
| Error/content redaction | Synthetic comment/provider/source/token sentinels are absent from API payloads, captured logs and saved workflow diagnostics | PASS |
| Live private GitHub behavior | Prohibited in this pass; no designated live account/repository authorization | NOT RUN |
| Authenticated browser response races | Source contract test passes; no authenticated fixture browser was available | VERIFICATION PENDING |

## Executed tests and checks

The suites below overlap; counts are reported per actual command and are not
summed into an inflated total.

| Check | Result |
|---|---|
| Focused issue/plan/workflow/private API and service suite | **90 passed** |
| New persisted private authorization API suite | **3 passed** |
| OAuth, encryption, ownership, sync, authorization and source-identity regressions | **55 passed** |
| Workflow, persisted authorization and leakage regressions | **65 passed** |
| Captured-log and private error-redaction rerun | **15 passed** |
| Read-only AI source/coding/testing/post-change regressions | **41 passed** |
| Frontend Node suite | **175 passed** |
| Frontend production build | PASS |
| Frontend ESLint | PASS |
| Python compileall (`backend/app`, `ai`, `github`) | PASS |
| Alembic heads | PASS — one head, `f3a4b5c6d7e8` |
| `git diff --check` | PASS (line-ending advisory only) |

Pytest emitted seven upstream Pydantic v1/Python 3.13 deprecation warnings; no
test failed because of them.

## Files changed

- `backend/app/api/v1/workflows.py`
- `backend/app/tests/api/test_day14_private_authorization_api.py`
- `backend/app/tests/api/test_engineering_plan.py`
- `backend/app/tests/api/test_issue_analysis.py`
- `backend/app/tests/api/test_issues.py`
- `backend/app/tests/api/test_workflows_api.py`
- `backend/app/tests/services/test_day14_private_workflow_security.py`
- `frontend/src/features/issues/pages/AIAnalysisPage.tsx`
- `frontend/src/features/issues/day14BatchC.test.mjs`
- Day 14 C.1 audit/status documents listed in this change set.

## Remaining limitations

- Mocked tests do not prove GitHub organization approval, live revocation, rate
  limiting, or a real private repository's issue/source permissions.
- Authenticated browser checks for disclosure focus, repository/account switching,
  and responsive layouts remain pending.
- Batch D publication-specific private error classification and fresh permission
  recheck are deliberately not started.
- The retention/deletion policy for saved private artifacts remains a product
  decision, not a C.1 implementation task.

## Acceptance decision

The four C.1 completion gates—migration, persisted authorization, cross-account
isolation and private-content leakage—have passing executed evidence. Batch C.1
is accepted for its deterministic/persisted scope. It is **not** evidence of live
private GitHub acceptance and does not authorize Batch D automatically.
