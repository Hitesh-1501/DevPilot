from unittest.mock import AsyncMock, patch

import pytest

from app.services.auth_service import AuthService


@pytest.mark.asyncio
async def test_create_authentication_tokens() -> None:
    service = AuthService.__new__(AuthService)

    service.session_service = AsyncMock()

    session = AsyncMock()
    session.refresh_token = "test-refresh-token"

    service.session_service.create_session.return_value = session

    with patch(
        "app.services.auth_service.create_access_token",
        return_value="test-access-token",
    ):
        result = await service.create_authentication_tokens(
            user_id="user-123",
        )

    assert result.access_token == "test-access-token"
    assert result.refresh_token == "test-refresh-token"
    assert result.token_type == "bearer"

    service.session_service.create_session.assert_awaited_once_with(
        user_id="user-123",
    )