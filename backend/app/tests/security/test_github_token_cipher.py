import pytest

from app.security.github_token_cipher import GitHubTokenCipher, GitHubTokenEncryptionError


def key(seed: int) -> bytes:
    return bytes([seed]) * 32


def test_encrypt_decrypt_and_no_plaintext_persistence() -> None:
    cipher = GitHubTokenCipher({"v1": key(1)}, "v1")
    result = cipher.encrypt("github-secret-token")
    assert "github-secret-token" not in result.ciphertext
    assert result.key_id == "v1"
    assert cipher.decrypt(ciphertext=result.ciphertext, nonce=result.nonce, key_id=result.key_id) == "github-secret-token"


def test_encrypt_uses_a_unique_nonce_for_each_credential() -> None:
    cipher = GitHubTokenCipher({"v1": key(1)}, "v1")

    first = cipher.encrypt("same-synthetic-token")
    second = cipher.encrypt("same-synthetic-token")

    assert first.nonce != second.nonce
    assert first.ciphertext != second.ciphertext


def test_wrong_key_and_tampered_ciphertext_fail_closed() -> None:
    cipher = GitHubTokenCipher({"v1": key(1)}, "v1")
    result = cipher.encrypt("secret")
    wrong = GitHubTokenCipher({"v1": key(2)}, "v1")
    with pytest.raises(GitHubTokenEncryptionError):
        wrong.decrypt(ciphertext=result.ciphertext, nonce=result.nonce, key_id="v1")
    tampered_bytes = bytearray(cipher._decode(result.ciphertext))
    tampered_bytes[0] ^= 1
    tampered = cipher._encode(bytes(tampered_bytes))
    with pytest.raises(GitHubTokenEncryptionError):
        cipher.decrypt(ciphertext=tampered, nonce=result.nonce, key_id="v1")


def test_key_rotation_uses_active_key_and_keeps_historical_decryption() -> None:
    original = GitHubTokenCipher({"old": key(1)}, "old").encrypt("secret")
    rotating = GitHubTokenCipher({"old": key(1), "new": key(2)}, "new")
    rotated = rotating.rotate(ciphertext=original.ciphertext, nonce=original.nonce, key_id="old")
    assert rotated.key_id == "new"
    assert rotating.decrypt(ciphertext=rotated.ciphertext, nonce=rotated.nonce, key_id="new") == "secret"


def test_missing_active_or_historical_key_is_rejected() -> None:
    with pytest.raises(GitHubTokenEncryptionError) as configuration_error:
        GitHubTokenCipher({}, "missing")
    assert configuration_error.value.code == "GITHUB_TOKEN_ENCRYPTION_CONFIGURATION_REQUIRED"
    cipher = GitHubTokenCipher({"v1": key(1)}, "v1")
    value = cipher.encrypt("secret")
    with pytest.raises(GitHubTokenEncryptionError) as missing_key_error:
        cipher.decrypt(ciphertext=value.ciphertext, nonce=value.nonce, key_id="retired")
    assert missing_key_error.value.code == "GITHUB_TOKEN_KEY_UNAVAILABLE"


def test_invalid_key_length_and_empty_tokens_are_rejected() -> None:
    with pytest.raises(GitHubTokenEncryptionError):
        GitHubTokenCipher({"short": b"too-short"}, "short")

    cipher = GitHubTokenCipher({"v1": key(1)}, "v1")
    with pytest.raises(GitHubTokenEncryptionError):
        cipher.encrypt("")


def test_cipher_errors_never_include_token_or_ciphertext_material() -> None:
    cipher = GitHubTokenCipher({"v1": key(1)}, "v1")
    value = cipher.encrypt("synthetic-secret-that-must-not-leak")

    with pytest.raises(GitHubTokenEncryptionError) as exc_info:
        cipher.decrypt(
            ciphertext=value.ciphertext[:-1] + ("A" if value.ciphertext[-1] != "A" else "B"),
            nonce=value.nonce,
            key_id="v1",
        )

    message = str(exc_info.value)
    assert exc_info.value.code == "GITHUB_TOKEN_DECRYPTION_FAILED"
    assert "synthetic-secret-that-must-not-leak" not in message
    assert value.ciphertext not in message
    assert value.nonce not in message
