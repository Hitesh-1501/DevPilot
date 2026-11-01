from unittest.mock import patch

import pytest

from app.core.config import settings
from app.security.github_token_cipher import GitHubTokenEncryptionError
from app.services.github_account_client_service import (
    GitHubAccountClientService,
)


def test_create_client_from_github_account():
    github_account = type(
        "FakeGitHubAccount",
        (),
        {
            "access_token": None,
            "access_token_ciphertext": "encrypted-token",
            "access_token_nonce": "nonce",
            "access_token_key_id": "test-key",
        },
    )()

    with (
        patch(
            "app.services.github_account_client_service.GitHubClient"
        ) as mock_client,
        patch(
            "app.services.github_account_client_service."
            "GitHubTokenCipher.from_settings"
        ) as cipher_factory,
    ):
        cipher_factory.return_value.decrypt.return_value = (
            "test-github-access-token"
        )

        client = GitHubAccountClientService.create_client(
            github_account,
        )

    mock_client.assert_called_once_with(
        "test-github-access-token",
    )

    assert client == mock_client.return_value
    cipher_factory.return_value.decrypt.assert_called_once_with(
        ciphertext="encrypted-token",
        nonce="nonce",
        key_id="test-key",
    )


def _account(**overrides):
    values = {
        "access_token": None,
        "access_token_ciphertext": None,
        "access_token_nonce": None,
        "access_token_key_id": None,
    }
    values.update(overrides)
    return type("FakeGitHubAccount", (), values)()


def test_legacy_plaintext_credential_requires_migration_or_reconnect(monkeypatch):
    monkeypatch.setattr(settings, "GITHUB_ALLOW_LEGACY_PLAINTEXT_TOKENS", False)

    with pytest.raises(GitHubTokenEncryptionError) as exc_info:
        GitHubAccountClientService.create_client(_account(access_token="legacy-synthetic-token"))

    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "GITHUB_CREDENTIAL_MIGRATION_REQUIRED"
    assert "legacy-synthetic-token" not in str(exc_info.value)


def test_missing_credential_requires_reauthorization(monkeypatch):
    monkeypatch.setattr(settings, "GITHUB_ALLOW_LEGACY_PLAINTEXT_TOKENS", False)

    with pytest.raises(GitHubTokenEncryptionError) as exc_info:
        GitHubAccountClientService.create_client(_account())

    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "GITHUB_REAUTHORIZATION_REQUIRED"


def test_encrypted_credential_reports_missing_server_key_configuration(monkeypatch):
    monkeypatch.setattr(settings, "GITHUB_TOKEN_ENCRYPTION_KEYS", "")
    monkeypatch.setattr(settings, "GITHUB_TOKEN_ACTIVE_KEY_ID", "")

    with pytest.raises(GitHubTokenEncryptionError) as exc_info:
        GitHubAccountClientService.create_client(
            _account(
                access_token_ciphertext="synthetic-ciphertext",
                access_token_nonce="synthetic-nonce",
                access_token_key_id="retired-key",
            )
        )

    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "GITHUB_TOKEN_ENCRYPTION_CONFIGURATION_REQUIRED"
