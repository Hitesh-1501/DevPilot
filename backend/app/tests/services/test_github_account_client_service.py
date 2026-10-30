from unittest.mock import patch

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
