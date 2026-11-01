# Day 14 Private Access Migration and Configuration Guide

This guide is for a controlled deployment of the Batch B schema and credential changes. Never test it against `devpilot_db`, production, or an existing developer database. Establish and confirm a disposable PostgreSQL database whose name ends in `_test` first.

## Required configuration

- `GITHUB_OAUTH_SCOPES=read:user,user:email` — identity login remains narrow.
- `GITHUB_PRIVATE_OAUTH_SCOPES=read:user,user:email,repo` — used only by the explicit private authorization action.
- `GITHUB_TOKEN_ENCRYPTION_KEYS` — comma-separated `key_id:base64url` entries. Each decoded key must be exactly 32 cryptographically random bytes.
- `GITHUB_TOKEN_ACTIVE_KEY_ID` — one key ID present in the keyring.
- `GITHUB_ALLOW_LEGACY_PLAINTEXT_TOKENS=false` — normal and production value. Set true only for a bounded, reviewed migration window if legacy runtime continuity is essential.

Provision keys in the deployment secret manager. Do not place them in source control, migration files, frontend variables, logs, screenshots or database rows. Back up the keyring separately under the organization's secret-recovery policy; loss of every key that protects a row makes that credential unrecoverable and requires GitHub reauthorization.

## Repository sync recovery

Repository sync now returns stable, sanitized credential categories before any
GitHub request is attempted:

- `GITHUB_TOKEN_ENCRYPTION_CONFIGURATION_REQUIRED`: configure the keyring and
  active key ID in the backend secret environment, then restart the backend.
- `GITHUB_TOKEN_KEY_UNAVAILABLE`: restore the historical key identified by the
  stored key ID from the approved secret backup, or reconnect the affected
  account. Do not replace the missing key with a different key under the same ID.
- `GITHUB_TOKEN_DECRYPTION_FAILED`: treat the stored credential or key material
  as inconsistent. Reconnect the account unless a verified backup restores the
  exact key material.
- `GITHUB_CREDENTIAL_MIGRATION_REQUIRED`: back up and test the restore path,
  configure encryption, and follow the dry-run/apply sequence below. If migration
  is not approved, reconnect through Repository Access instead.
- `GITHUB_REAUTHORIZATION_REQUIRED` or `GITHUB_AUTHENTICATION_FAILED`: reconnect
  the GitHub account. Private access is an explicit follow-up action; normal
  identity login must not silently request the broad classic `repo` scope.

The repository page preserves already stored repository rows after a failed
sync and offers either a safe retry or a link to review the GitHub connection.
It does not migrate rows, alter OAuth scopes or retry mutations automatically.

## Safe rollout sequence

1. Back up the target environment and verify the restore procedure.
2. Configure an active key plus any retained historical keys. Validate configuration in a non-production process.
3. On a dedicated `_test` database, run `python -m alembic -c backend/alembic.ini upgrade e2f3a4b5c6d7`.
4. Confirm the four encrypted credential fields/status evidence and account-scoped repository constraint exist. Confirm repository, issue and workflow IDs/FKs are unchanged.
5. Dry-run legacy conversion:
   `python backend/scripts/migrate_github_tokens.py`
6. Review only the database name and candidate count. The command never prints tokens.
7. Apply with exact database confirmation:
   `python backend/scripts/migrate_github_tokens.py --apply --confirm-database <exact_test_database_name>`
8. Repeat the dry-run. It must report zero plaintext conversion candidates (idempotency).
9. Verify encrypted records decrypt only through the backend accessor, new OAuth records have no plaintext value, and API/log output contains no credential material.
10. Run account A/B repository sync and ownership tests, then the complete API regression suite.
11. Deploy schema/code/config using the normal reviewed release process. Do not remove the legacy column in this batch; that requires evidence that conversion succeeded everywhere.

## Key rotation

1. Add the new key to `GITHUB_TOKEN_ENCRYPTION_KEYS` while retaining every old key still referenced by a row.
2. Set `GITHUB_TOKEN_ACTIVE_KEY_ID` to the new ID. New credentials immediately use it.
3. Dry-run `python backend/scripts/migrate_github_tokens.py --rotate`.
4. Apply with `--rotate --apply --confirm-database <exact_database_name>`.
5. Re-run the dry-run and verify zero rotation candidates and successful backend-only decryption.
6. Remove an old key only after a database query and tested backup prove no row references its ID.

Rotation is authenticated decrypt-and-reencrypt. A wrong, missing or modified historical key fails closed; do not replace that failure with plaintext fallback.

## Rollback

Application rollback that still understands the added nullable fields can leave the schema in place. A schema downgrade to the legacy revision is intentionally refused when encrypted-only credentials or account-scoped duplicate repository IDs cannot be represented.

If a reviewed emergency downgrade is unavoidable:

1. Keep all encryption keys available.
2. Run a dry-run with `--restore-plaintext` against the explicitly confirmed database.
3. Apply `--restore-plaintext --apply --confirm-database <exact_database_name>`.
4. Verify restoration without printing values.
5. Confirm no duplicate `github_id` exists across accounts.
6. Only then run the Alembic downgrade.

Restoring plaintext reintroduces the original P0 risk and is a short-lived rollback measure, not an accepted steady state. Revoke/reconnect GitHub credentials if key integrity is uncertain.

## Verification ledger

Record database identity, revision before/after, row counts, candidate counts, constraint/FK checks, API tests and rollback result. Sanitize evidence. Do not record tokens, ciphertext, private repository names or source content.

Batch B.1 executed this sequence on `devpilot_day14_b1_test` using dedicated
PostgreSQL/Redis containers. Upgrade, both unsafe-downgrade refusals, controlled
downgrade, re-upgrade, conversion, idempotency, rotation, wrong-key failure,
transactional interruption recovery and account A/B persistence all passed.
Exact sanitized evidence is recorded in
`DAY_14_BATCH_B1_MIGRATION_ACCEPTANCE.md`.

This evidence does not authorize using the same commands against a developer or
production database. The checked-in backend virtual environment remains
incomplete; reconstruct it with the pinned requirements through the normal
reviewed process before deployment rehearsal. Live private GitHub authorization
and authenticated browser acceptance also remain separate pending checks.
