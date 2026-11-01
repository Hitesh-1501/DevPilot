# Day 14 Batch B — Private Repository Discovery Audit

## Verdict

**IMPLEMENTED — VERIFICATION PENDING (PARTIAL acceptance).** The source changes and safe deterministic checks pass, but the account-scoped migration and API authorization matrix were not run because no positively identified disposable PostgreSQL/Redis environment was available. No real private repository or live GitHub authorization was used.

Branch: `codex/day-14-private-repository-support`  
Baseline HEAD: `1485dde`

## Security changes

- New GitHub credentials use AES-256-GCM authenticated encryption with externally supplied, versioned keys. Ciphertext, nonce and key ID are stored separately; keys remain outside PostgreSQL and frontend code.
- The classic OAuth identity flow remains `read:user,user:email`. Private access is a separate, authenticated, explicit action requesting `read:user,user:email,repo` and warning that classic `repo` is broad.
- OAuth state is single-use, browser-bound and purpose-bound. Private authorization is also bound to the initiating DevPilot user and existing GitHub identity. The callback verifies the scopes GitHub actually returns and rejects account substitution.
- A later identity-only login does not overwrite a previously authorized private credential. Denial or missing `repo` leaves identity-only functionality available.
- Repository identity is migrated from global `github_id` uniqueness to `UNIQUE(github_account_id, github_id)`. Synchronization lookups and upserts require the current GitHub account.
- `/user/repos` explicitly requests all repositories affiliated through ownership, collaboration or organization membership. Synchronization is bounded and reports complete versus partial results and a continuation page.
- Missing rows are marked unavailable only after a complete authoritative sync beginning at page 1. Authentication, permission, rate-limit, connection and other provider failures save only a safe category and never tombstone repositories.
- Unavailable repositories remain visible as historical records but cannot be selected for new configuration, issue operations, workflow start/task execution, post-change execution or publication mutations. Saved workflow/publication reads remain readable.

Organization policy cannot be conclusively inferred from a missing repository or generic 404. The UI therefore provides reconnect/access guidance without claiming that organization approval is definitely required.

## Encryption and migration contract

`GitHubTokenCipher` uses `cryptography`'s AES-GCM implementation, a random 96-bit nonce, versioned associated data, a configured active key ID and a keyring that retains historical decryption keys. Wrong keys and modified ciphertext fail closed. `cryptography==46.0.3` is the only new direct dependency and is required to avoid custom cryptography.

Migration `e2f3a4b5c6d7` is staged: it adds encrypted fields and scope/status evidence, keeps the legacy plaintext column nullable, changes repository uniqueness without changing primary/foreign keys, and adds repository availability evidence. `backend/scripts/migrate_github_tokens.py` is dry-run by default, requires exact database-name confirmation for writes, supports idempotent plaintext conversion, active-key rotation and controlled plaintext restoration before downgrade. Normal runtime plaintext fallback is disabled unless the explicitly temporary migration flag is enabled.

## Frontend states

The existing repository selector now represents identity-only/private-authorized states, broad-scope disclosure, authorization progress/failure, private visibility, unavailable historical rows, partial sync continuation, safe retry and duplicate-action prevention. Sync refreshes connection evidence, invalidates a newly unavailable selection, and never starts OAuth or synchronization on navigation.

## Files changed

- Configuration/dependency: `backend/requirements.txt`, `backend/app/core/config.py`
- Encryption/migration: `backend/app/security/github_token_cipher.py`, `backend/alembic/versions/e2f3a4b5c6d7_private_repository_security_foundation.py`, `backend/scripts/migrate_github_tokens.py`
- Models/repositories: `backend/app/models/github_account.py`, `backend/app/models/repository.py`, `backend/app/repositories/github_account_repository.py`, `backend/app/repositories/repository_repository.py`
- Services/utilities: `backend/app/services/github_account_client_service.py`, `backend/app/services/github_account_service.py`, `backend/app/services/github_oauth_service.py`, `backend/app/services/oauth_state_service.py`, `backend/app/services/repository_sync_service.py`, `backend/app/utils/github_oauth.py`
- APIs/schemas: `backend/app/api/v1/auth.py`, `backend/app/api/v1/github.py`, `backend/app/api/v1/issues.py`, `backend/app/api/v1/workflows.py`, `backend/app/schemas/auth.py`, `backend/app/schemas/repository.py`
- GitHub abstraction: `github/repositories/fetcher.py`
- Frontend: `frontend/src/features/auth/pages/GitHubCallbackPage.tsx`, `frontend/src/features/auth/utils/oauthCallbackState.ts`, `frontend/src/features/onboarding/api/githubApi.ts`, `frontend/src/features/onboarding/pages/RepositoryAccessPage.tsx`, `frontend/src/features/onboarding/styles/repository-access.css`
- Tests: `backend/app/tests/security/test_github_token_cipher.py`, `backend/app/tests/services/test_day14_private_repository_security.py`, `backend/app/tests/github/repositories/test_fetcher.py`, `backend/app/tests/services/test_github_oauth_service.py`, `backend/app/tests/services/test_oauth_state_service.py`, `backend/app/tests/utils/test_github_oauth.py`, `frontend/src/features/onboarding/day14BatchB.test.mjs`, `frontend/src/features/workflow/day12BatchB.test.mjs`
- Documentation: this audit, `DAY_14_PRIVATE_ACCESS_MIGRATION_GUIDE.md`, and status updates in the Day 14 access matrix, risk register and batch plan

## Executed verification

| Check | Result |
|---|---|
| Token cipher + OAuth URL utility tests | **PASS — 7 passed** |
| Focused frontend auth/onboarding tests | **PASS — 12 passed** |
| Full frontend Node suite | **PASS — 172 passed** |
| Frontend ESLint | **PASS** |
| Frontend TypeScript/Vite production build | **PASS** (existing large-chunk warning only) |
| Python `compileall` for backend/scripts/GitHub | **PASS** |
| Alembic head inspection | **PASS — one head `e2f3a4b5c6d7`** |
| New async account/sync unit file | **BLOCKED** — pytest async initialization hung in this managed Windows executor and was stopped after 30 seconds |
| Project backend virtual environment dependency check | **BLOCKED** — its existing `cryptography` install lacks `AESGCM`; the pinned `46.0.3` dependency is present in requirements and tests passed with the system Python, but the project venv still needs a reviewed dependency install |
| PostgreSQL migration upgrade/downgrade/re-upgrade | **BLOCKED / NOT RUN** — no approved isolated `_test` database was established |
| Persisted two-account API/constraint tests | **BLOCKED / NOT RUN** — PostgreSQL/Redis isolation unavailable |
| Authenticated browser/private OAuth | **NOT RUN** — would require an explicitly approved private fixture and live GitHub authorization |

No Gemini call, GitHub write, live private read, publication, commit, push or deployment occurred.

## Remaining blockers and limitations

- Run the migration and cross-account API suite on disposable PostgreSQL/Redis before acceptance. This must prove row/FK preservation and two account rows with the same GitHub repository ID.
- Execute deterministic callback/state tests in a working async environment and browser-check denial, missing scope, account switching, keyboard and responsive behavior.
- The classic `repo` scope is inherently broad; repository-level permissions still require fresh checks. Stored scopes are evidence, not proof of current access.
- Confirmed organization approval state is unavailable from omission/404 alone; current messaging must remain cautious.
- Batch C still owns private issue/source/AI disclosure and leakage evidence. Batch D owns deeper publication error classification and live permission rechecks. Neither batch was started here.

## Batch B status

The P0 plaintext-normal-path, silent scope escalation and global repository collision defects are addressed in implementation. Because the safety-critical schema and persisted authorization cases were not executed against isolated infrastructure, Batch B is **not fully accepted**.

## Batch B.1 verification update — 2026-10-30

The earlier blocked migration and persisted authorization gates were executed in
dedicated PostgreSQL/Redis containers. Upgrade/downgrade/re-upgrade, foreign-key
preservation, encrypted-only conversion, key rotation, unsafe rollback refusal,
two-account shared-repository persistence and database-backed ownership APIs all
passed. Async tests run successfully in the approved local execution context;
the managed sandbox itself still blocks Windows asyncio socket-pair setup.

One real regression was fixed: issue synchronization now retains the authorized
GitHub account returned by the ownership guard instead of referencing an
undefined variable. See `DAY_14_BATCH_B1_SECURITY_VERIFICATION_AUDIT.md` and
`DAY_14_BATCH_B1_MIGRATION_ACCEPTANCE.md` for exact evidence. Batch B is now
**PARTIALLY ACCEPTED**: the P0 migration/ownership gates pass, while live private
GitHub and authenticated responsive-browser acceptance remain not run/blocked.
