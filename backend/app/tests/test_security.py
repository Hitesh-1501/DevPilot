from app.core.security import (
    create_access_token,
    decode_access_token,
    get_user_id_from_token,
)


def test_create_and_decode_access_token() -> None:
    user_id = "test-user-id"

    token = create_access_token(user_id)

    payload = decode_access_token(token)

    assert payload["sub"] == user_id
    assert payload["type"] == "access"


def test_get_user_id_from_access_token() -> None:
    user_id = "test-user-id"

    token = create_access_token(user_id)

    assert get_user_id_from_token(token) == user_id