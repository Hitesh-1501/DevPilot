# Day 14 Batch B.1 — Private Repository Security Verification

## Verdict

**PARTIAL ACCEPTANCE.** The security-critical migration, encrypted credential
conversion, account-scoped database identity, persisted ownership APIs, mocked
OAuth contracts, workflow safeguards and frontend regressions now have executed
evidence. No unresolved P0 token-storage or repository-ownership defect was
found. Full acceptance is withheld because live private GitHub authorization,
authenticated responsive browser evidence and the checked-in backend virtual
environment remain unverified or unavailable.

Branch: `codex/day-14-private-repository-support`  
Baseline HEAD: `1485dde`

## Environment

- Dedicated PostgreSQL container: `devpilot-day14-b1-postgres`, database
  `devpilot_day14_b1_test`, host port `55432`.
- Dedicated Redis container: `devpilot-day14-b1-redis`, host port `56379`, test
  database 15.
- Existing developer containers on ports 5433/6379 were not touched.
- System Python 3.13.7 supplied pytest 8.3.4, pytest-asyncio 0.25.3 and
  cryptography 46.0.3. Asyncio tests required the approved local execution
  context because the managed network sandbox blocks Windows socket-pair setup.
- No production secrets, live provider credentials or real repository data were
  loaded into fixtures.

## Actual verification

### Migration and credentials

The complete upgrade/downgrade/re-upgrade matrix passed. Legacy IDs and foreign
keys remained stable. The same GitHub repository ID can exist once per account,
cannot be duplicated inside one account, and is never reassigned during sync.
Both downgrade fail-closed conditions were observed. The legacy token script
passed dry-run, exact-name refusal, conversion, idempotency, key rotation,
wrong-key rejection, transactional interruption recovery and controlled
synthetic rollback. See `DAY_14_BATCH_B1_MIGRATION_ACCEPTANCE.md`.

The token cipher suite now explicitly covers nonce uniqueness, invalid key
length, empty tokens and redacted failure messages in addition to round-trip,
tamper, wrong/unknown key and rotation behavior. New credentials remain
encrypted-only in normal configuration; runtime plaintext fallback remains off.

### OAuth authorization

- Identity login continues to request only `read:user,user:email`.
- Private access starts only from the authenticated `POST /auth/github/private`
  action and stores a browser/user/GitHub-identity/purpose-bound state.
- Tests verify the broad `repo` scope is requested only by that action.
- The callback checks scopes actually granted by GitHub; missing `repo` is
  rejected before encryption/persistence.
- Identity-only login does not replace an existing private credential.
- Invalid/expired state and denial remain bounded redirects and do not expose
  credentials to frontend schemas.

### Ownership, synchronization and workflow safety

- Raw PostgreSQL and repository/API tests prove two accounts can independently
  own the same GitHub repository identity and that foreign row lookup is denied.
- Sync lookup/reconciliation is explicitly account-scoped. Pagination and
  authoritative completion behavior pass deterministic tests. Partial/failure
  paths retain historical rows by implementation contract; no live revoked or
  organization-policy response was requested.
- Issue, workflow and publication suites passed **75/75**. Approval and
  publication gates were not changed and no publication request occurred.

## Reproduced defects fixed

1. `sync_repository_issues` discarded the owned `GitHubAccount` returned by
   `_get_owned_repository` and then referenced an undefined variable. The API
   returned 500 before creating the mocked GitHub client. It now retains the
   authorized account and a regression test verifies the client receives the
   same account/user identity.
2. OAuth API and GitHub-client tests still asserted the pre-purpose-state and
   plaintext-client contracts. They now exercise `consume_state`, purpose-aware
   redirects, structured granted scopes and encrypted-only client creation.
3. Cipher regression coverage did not explicitly prove nonce uniqueness,
   invalid-key rejection or error redaction. Those checks were added.

## Tests

| Suite | Result |
|---|---|
| Cipher security | PASS — 7 |
| Deterministic async OAuth/state/fetcher/account scope | PASS — 35; 5 live deselected |
| Persisted repository/API isolation | PASS — 15 |
| Identity/private OAuth API | PASS — 8 |
| Repository sync/encrypted client | PASS — 3; 1 live deselected |
| Issue/workflow/publication | PASS — 75 |
| Frontend Node | PASS — 172 |
| Frontend production build | PASS (existing chunk-size warning only) |
| Frontend ESLint | PASS |
| Live GitHub/private OAuth | NOT RUN — prohibited without explicit live authorization |
| Authenticated browser/responsive matrix | BLOCKED — no reachable authenticated browser fixture in this executor |
| Checked-in backend venv | BLOCKED — incomplete pip/pytest/cryptography installation |

## Files changed in Batch B.1

- `backend/app/api/v1/issues.py`
- `backend/app/tests/api/test_issues.py`
- `backend/app/tests/api/test_github_oauth.py`
- `backend/app/tests/security/test_github_token_cipher.py`
- `backend/app/tests/services/test_github_account_client_service.py`
- This audit and migration acceptance checklist
- Status appendices in the existing Batch B audit, risk register, access matrix,
  batch plan and migration guide

## Remaining requirements

- Repair/recreate `backend/.venv` through the reviewed pinned requirements
  process, then rerun the same backend suites from that environment.
- Perform fixture-backed authenticated browser checks for disclosure, denial,
  reconnect, partial/unavailable states, account switching, keyboard behavior
  and widths 1440/1024/768/390.
- A separately authorized disposable private GitHub repository is still required
  to prove actual GitHub and organization authorization. No live write is needed
  or authorized for Batch B.1.
- Batch C provider/private-content boundaries and Batch D publication
  classification remain intentionally out of scope and were not started.

No Gemini request, live GitHub read/write, generated-code execution, commit,
push, merge, deployment, developer-database mutation or security-gate weakening
occurred.
