from app.core.security import (
    create_access_token,
    decode_access_token,
    get_user_id_from_token,
)
from app.core.security import (
    create_refresh_token,
    get_refresh_token_expiration,
)


def test_create_access_token() -> None:
    user_id = "test-user-id"

    token = create_access_token(user_id)

    assert isinstance(token, str)
    assert token


def test_decode_access_token() -> None:
    user_id = "test-user-id"

    token = create_access_token(user_id)
    payload = decode_access_token(token)

    assert payload["sub"] == user_id
    assert payload["type"] == "access"
    assert "iat" in payload
    assert "exp" in payload


def test_get_user_id_from_token() -> None:
    user_id = "test-user-id"

    token = create_access_token(user_id)

    assert get_user_id_from_token(token) == user_id

def test_create_refresh_token() -> None:
    token = create_refresh_token()

    assert isinstance(token, str)
    assert len(token) > 50