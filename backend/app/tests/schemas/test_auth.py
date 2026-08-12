from app.schemas.auth import (
    AuthTokenResponse,
    MessageResponse,
    RefreshTokenRequest,
)


def test_auth_token_response() -> None:
    response = AuthTokenResponse(
        access_token="access-token",
        refresh_token="refresh-token",
        expires_in=1800,
    )

    assert response.access_token == "access-token"
    assert response.refresh_token == "refresh-token"
    assert response.token_type == "bearer"
    assert response.expires_in == 1800


import pytest
from pydantic import ValidationError

from app.schemas.auth import RefreshTokenRequest


def test_refresh_token_request() -> None:
    request = RefreshTokenRequest(
        refresh_token="valid-refresh-token",
    )

    assert request.refresh_token == "valid-refresh-token"

def test_message_response() -> None:
    response = MessageResponse(
        message="Successfully logged out.",
    )

    assert response.message == "Successfully logged out."