from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_github_exchange_invalid_code(
    client: AsyncClient,
):
    with patch(
        "app.api.v1.auth.OAuthHandoffService"
    ) as mock_handoff:

        mock_handoff.return_value.consume_handoff = (
            AsyncMock(return_value=None)
        )

        response = await client.post(
            "/api/v1/auth/github/exchange",
            json={
                "code": "invalid-code",
            },
        )

    assert response.status_code == 401

    data = response.json()

    assert data["error"]["code"] == "AUTHENTICATION_ERROR"


@pytest.mark.asyncio
async def test_github_exchange_success(
    client: AsyncClient,
):
    handoff_tokens = {
        "access_token": "test-access-token",
        "refresh_token": "test-refresh-token",
        "token_type": "bearer",
        "expires_in": "1800",
    }

    with patch(
        "app.api.v1.auth.OAuthHandoffService"
    ) as mock_handoff:

        mock_handoff.return_value.consume_handoff = (
            AsyncMock(return_value=handoff_tokens)
        )

        response = await client.post(
            "/api/v1/auth/github/exchange",
            json={
                "code": "valid-handoff-code",
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"] == "test-access-token"
    assert data["refresh_token"] == "test-refresh-token"
    assert data["token_type"] == "bearer"
    assert data["expires_in"] == 1800