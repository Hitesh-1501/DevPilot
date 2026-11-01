# Day 14 Batch B.1 — Migration Acceptance

Date: 2026-10-30  
Branch: `codex/day-14-private-repository-support`  
Baseline HEAD: `1485dde`

All database work below used the disposable PostgreSQL database
`devpilot_day14_b1_test` at `127.0.0.1:55432` and isolated Redis at
`127.0.0.1:56379/15`. The existing developer PostgreSQL/Redis containers were
not used or modified. Fixtures used synthetic accounts, tokens, repository
metadata and workflow records only.

## Schema and ownership checklist

| Check | Result | Sanitized evidence |
|---|---|---|
| Database identity guard | PASS | Name ended `_test`; rejected development/production names before writes. |
| Upgrade to previous revision | PASS | Fresh database upgraded to `d1e2f3a4b5c6`. |
| Representative legacy fixtures | PASS | 2 users, 2 GitHub accounts, 1 repository, 1 issue, 1 analysis, 1 approved plan and 1 workflow run inserted. |
| Upgrade `d1e2f3a4b5c6 -> e2f3a4b5c6d7` | PASS | Transactional Alembic upgrade completed. |
| Encrypted credential fields | PASS | Ciphertext, nonce and key-ID columns are nullable for staged conversion; legacy plaintext becomes nullable. |
| Scope/status evidence | PASS | Granted scopes, connection status, access/sync timestamps/status and bounded error category exist. |
| Repository availability evidence | PASS | Availability status, last verification time and unavailable time exist. |
| Primary/FK preservation | PASS | Original repository ID, issue relation, plan source identity and workflow/run relation remained unchanged. |
| Existing account association | PASS | Repository remained associated with account A after migration. |
| Account-scoped uniqueness | PASS | The same synthetic GitHub repository ID was persisted for account A and B in independent rows. |
| Same-account duplicate rejection | PASS | `uq_repositories_account_github_id` rejected a second row for account A. |
| Unsafe duplicate downgrade | PASS | Downgrade refused while the cross-account duplicate GitHub ID existed. |
| Unsafe encrypted-only downgrade | PASS | Downgrade refused while any account lacked legacy plaintext. |
| Controlled downgrade | PASS | After using synthetic plaintext and removing the duplicate-only fixture, downgrade completed and removed all Batch B columns while preserving history. |
| Re-upgrade | PASS | Database returned to `e2f3a4b5c6d7`. |
| Alembic heads | PASS | Exactly one head: `e2f3a4b5c6d7`. |

## Credential conversion checklist

| Check | Result | Sanitized evidence |
|---|---|---|
| AES-GCM round trip | PASS | Deterministic unit suite. |
| Unique nonce | PASS | Encrypting the same synthetic token twice produced different nonce/ciphertext pairs. |
| Wrong key / unknown key / tamper | PASS | All fail closed with bounded errors. |
| Missing active key / invalid key length / empty token | PASS | All rejected before persistence. |
| Dry run | PASS | `mode=encrypt candidates=2 applied=False`. |
| Exact database confirmation | PASS | An incorrect database name was refused without mutation. |
| Synthetic conversion | PASS | Two candidates converted; both became encrypted-only and ciphertext contained no fixture token text. |
| Idempotent conversion | PASS | Immediate second apply reported zero candidates. |
| Active-key rotation | PASS | Dry run found two candidates, apply converted both, second apply found zero. |
| Historical key readability | PASS | Rotation used a keyring containing the old and new ephemeral keys. |
| Wrong-key script failure | PASS | Restore attempt failed authentication and did not produce plaintext. |
| Interrupted migration recovery | PASS | A deliberately malformed second synthetic ciphertext caused the transaction to fail; the first decrypted ORM value was rolled back and both protected fixture rows remained plaintext-null. |
| Controlled plaintext restoration | PASS | Exercised only with synthetic credentials to satisfy the rollback precondition. |
| Secret-safe output | PASS | Script output contained database name, mode, candidate count and applied flag only. No token or key value was printed. |
| Unrelated rows | PASS | User, issue and workflow fixture counts/relations remained intact. |

## Executed regression evidence

- Token cipher: **7 passed**.
- Deterministic OAuth/state/fetcher/account-scope group: **35 passed**, 5 live tests deselected.
- Database repository/API isolation: **15 passed**.
- Identity/private OAuth API tests: **8 passed**.
- Sync/encrypted-client tests: **3 passed**, 1 live test deselected.
- Issue/workflow/publication safety: **75 passed** after the reproduced issue-sync regression was corrected.
- Frontend Node tests: **172 passed**.
- Frontend build and ESLint: **PASS**.

## Blocked and not-run evidence

- The checked-in `backend/.venv` is incomplete: its namespace packages do not
  provide runnable `pip`/`pytest`, and its cryptography package cannot report a
  normal installed distribution. Tests therefore used the existing system
  Python 3.13 environment, where `cryptography 46.0.3`, pytest 8.3.4 and
  pytest-asyncio 0.25.3 are available. Repairing that venv requires the normal
  reviewed dependency-install process.
- No live GitHub OAuth/private repository access was attempted. Mocked OAuth is
  not proof of current GitHub or organization authorization.
- Authenticated browser checks at 1440/1024/768/390 were not available in this
  executor and remain pending.

Migration verdict: **PASS**. Batch B.1 overall remains **PARTIAL ACCEPTANCE**
because live private authorization and authenticated responsive browser evidence
were explicitly not run, and the intended project virtual environment is not
dependency-ready.
