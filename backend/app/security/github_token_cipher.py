from __future__ import annotations

import base64
import os
from dataclasses import dataclass

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings
from app.core.exceptions import AppException


class GitHubTokenEncryptionError(AppException):
    def __init__(
        self,
        message: str = "GitHub credential encryption is unavailable.",
        *,
        code: str = "GITHUB_TOKEN_ENCRYPTION_UNAVAILABLE",
        status_code: int = 503,
    ) -> None:
        super().__init__(message=message, status_code=status_code, code=code)


@dataclass(frozen=True)
class EncryptedGitHubToken:
    ciphertext: str
    nonce: str
    key_id: str


class GitHubTokenCipher:
    """Versioned AES-GCM protection for backend-only GitHub credentials."""

    AAD_PREFIX = b"devpilot:github-oauth-token:v1:"

    def __init__(self, keys: dict[str, bytes], active_key_id: str) -> None:
        if not active_key_id or active_key_id not in keys:
            raise GitHubTokenEncryptionError(
                "GitHub credential encryption is not configured on this DevPilot server.",
                code="GITHUB_TOKEN_ENCRYPTION_CONFIGURATION_REQUIRED",
            )
        if any(len(key) != 32 for key in keys.values()):
            raise GitHubTokenEncryptionError(
                "GitHub credential encryption is not configured correctly on this DevPilot server.",
                code="GITHUB_TOKEN_ENCRYPTION_CONFIGURATION_REQUIRED",
            )
        self._keys = dict(keys)
        self.active_key_id = active_key_id

    @classmethod
    def from_settings(cls) -> "GitHubTokenCipher":
        keys: dict[str, bytes] = {}
        for item in settings.GITHUB_TOKEN_ENCRYPTION_KEYS.split(","):
            item = item.strip()
            if not item:
                continue
            key_id, separator, encoded = item.partition(":")
            if not separator or not key_id.strip() or not encoded.strip():
                raise GitHubTokenEncryptionError(
                    "GitHub credential encryption is not configured correctly on this DevPilot server.",
                    code="GITHUB_TOKEN_ENCRYPTION_CONFIGURATION_REQUIRED",
                )
            try:
                keys[key_id.strip()] = base64.urlsafe_b64decode(encoded.strip() + "=" * (-len(encoded.strip()) % 4))
            except (ValueError, TypeError) as error:
                raise GitHubTokenEncryptionError(
                    "GitHub credential encryption is not configured correctly on this DevPilot server.",
                    code="GITHUB_TOKEN_ENCRYPTION_CONFIGURATION_REQUIRED",
                ) from error
        return cls(keys, settings.GITHUB_TOKEN_ACTIVE_KEY_ID.strip())

    @staticmethod
    def _encode(value: bytes) -> str:
        return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")

    @staticmethod
    def _decode(value: str) -> bytes:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))

    def _aad(self, key_id: str) -> bytes:
        return self.AAD_PREFIX + key_id.encode("utf-8")

    def encrypt(self, token: str) -> EncryptedGitHubToken:
        if not token:
            raise GitHubTokenEncryptionError("An empty GitHub credential cannot be encrypted.")
        nonce = os.urandom(12)
        encrypted = AESGCM(self._keys[self.active_key_id]).encrypt(
            nonce, token.encode("utf-8"), self._aad(self.active_key_id)
        )
        return EncryptedGitHubToken(
            ciphertext=self._encode(encrypted), nonce=self._encode(nonce), key_id=self.active_key_id
        )

    def decrypt(self, *, ciphertext: str, nonce: str, key_id: str) -> str:
        key = self._keys.get(key_id)
        if key is None:
            raise GitHubTokenEncryptionError(
                "The key required to read this GitHub connection is unavailable. Restore the configured key or reconnect GitHub.",
                code="GITHUB_TOKEN_KEY_UNAVAILABLE",
            )
        try:
            plaintext = AESGCM(key).decrypt(
                self._decode(nonce), self._decode(ciphertext), self._aad(key_id)
            )
            return plaintext.decode("utf-8")
        except Exception as error:
            raise GitHubTokenEncryptionError(
                "The saved GitHub connection could not be authenticated. Reconnect GitHub before repository access.",
                code="GITHUB_TOKEN_DECRYPTION_FAILED",
                status_code=409,
            ) from error

    def rotate(self, *, ciphertext: str, nonce: str, key_id: str) -> EncryptedGitHubToken:
        return self.encrypt(self.decrypt(ciphertext=ciphertext, nonce=nonce, key_id=key_id))
