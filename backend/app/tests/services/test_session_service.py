from unittest.mock import AsyncMock, patch

import pytest

from app.services.session_service import SessionService


@pytest.mark.asyncio
async def test_create_session() -> None:
    service = SessionService.__new__(SessionService)

    service.repository = AsyncMock()

    expected_session = object()

    service.repository.create.return_value = expected_session

    with patch(
        "app.services.session_service.create_refresh_token",
        return_value="test-refresh-token",
    ), patch(
        "app.services.session_service.get_refresh_token_expiration",
    ) as mock_expiration:

        result = await service.create_session("user-123")

    assert result is expected_session

    service.repository.create.assert_awaited_once()

    mock_expiration.assert_called_once()