"""Explicit, idempotent GitHub OAuth token encryption migration.

Dry-run is the default. Applying requires the current database name as an
explicit confirmation and never prints token material.
"""

from __future__ import annotations

import argparse
import asyncio

from sqlalchemy import select, text

from app.database.session import AsyncSessionLocal
from app.models.github_account import GitHubAccount
from app.security.github_token_cipher import GitHubTokenCipher


async def run(
    *,
    apply: bool,
    confirm_database: str | None,
    restore_plaintext: bool,
    rotate: bool,
) -> None:
    cipher = GitHubTokenCipher.from_settings()
    async with AsyncSessionLocal() as db:
        database_name = (await db.execute(text("select current_database()"))).scalar_one()
        if apply and confirm_database != database_name:
            raise SystemExit("Refusing to mutate: --confirm-database must exactly match current_database().")

        accounts = list((await db.execute(select(GitHubAccount).order_by(GitHubAccount.id))).scalars())
        candidates = 0
        for account in accounts:
            if restore_plaintext:
                if account.access_token is None and account.access_token_ciphertext:
                    candidates += 1
                    if apply:
                        account.access_token = cipher.decrypt(
                            ciphertext=account.access_token_ciphertext,
                            nonce=account.access_token_nonce or "",
                            key_id=account.access_token_key_id or "",
                        )
                continue

            if rotate:
                if (
                    account.access_token_ciphertext
                    and account.access_token_key_id != cipher.active_key_id
                ):
                    candidates += 1
                    if apply:
                        encrypted = cipher.rotate(
                            ciphertext=account.access_token_ciphertext,
                            nonce=account.access_token_nonce or "",
                            key_id=account.access_token_key_id or "",
                        )
                        account.access_token_ciphertext = encrypted.ciphertext
                        account.access_token_nonce = encrypted.nonce
                        account.access_token_key_id = encrypted.key_id
                continue

            if account.access_token and not account.access_token_ciphertext:
                candidates += 1
                if apply:
                    encrypted = cipher.encrypt(account.access_token)
                    account.access_token_ciphertext = encrypted.ciphertext
                    account.access_token_nonce = encrypted.nonce
                    account.access_token_key_id = encrypted.key_id
                    account.access_token = None

        if apply:
            await db.commit()
        else:
            await db.rollback()
        mode = "restore" if restore_plaintext else "rotate" if rotate else "encrypt"
        print(f"database={database_name} mode={mode} candidates={candidates} applied={apply}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--confirm-database")
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument("--restore-plaintext", action="store_true")
    operation.add_argument("--rotate", action="store_true")
    args = parser.parse_args()
    asyncio.run(
        run(
            apply=args.apply,
            confirm_database=args.confirm_database,
            restore_plaintext=args.restore_plaintext,
            rotate=args.rotate,
        )
    )


if __name__ == "__main__":
    main()
