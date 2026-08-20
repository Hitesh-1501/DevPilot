from unittest.mock import AsyncMock

import pytest

from app.services.oauth_handoff_service import OAuthHandoffService


@pytest.fixture
def redis():
    return AsyncMock()


@pytest.fixture
def service(redis):
    return OAuthHandoffService(redis)


@pytest.mark.asyncio
async def test_create_handoff(
    service: OAuthHandoffService,
    redis: AsyncMock,
):
    code = await service.create_handoff(
        access_token="access-token",
        refresh_token="refresh-token",
        token_type="bearer",
        expires_in=1800,
    )

    assert code
    assert isinstance(code, str)

    redis.hset.assert_awaited_once()
    redis.expire.assert_awaited_once_with(
        f"oauth:handoff:{code}",
        60,
    )


@pytest.mark.asyncio
async def test_consume_handoff(
    service: OAuthHandoffService,
    redis: AsyncMock,
):
    code = "test-handoff-code"

    redis.hgetall.return_value = {
        "access_token": "access-token",
        "refresh_token": "refresh-token",
        "token_type": "bearer",
        "expires_in": "1800",
    }

    result = await service.consume_handoff(code)

    assert result == {
        "access_token": "access-token",
        "refresh_token": "refresh-token",
        "token_type": "bearer",
        "expires_in": "1800",
    }

    redis.hgetall.assert_awaited_once_with(
        f"oauth:handoff:{code}",
    )

    redis.delete.assert_awaited_once_with(
        f"oauth:handoff:{code}",
    )


@pytest.mark.asyncio
async def test_consume_handoff_invalid_code(
    service: OAuthHandoffService,
    redis: AsyncMock,
):
    code = "invalid-code"

    redis.hgetall.return_value = {}

    result = await service.consume_handoff(code)

    assert result is None

    redis.hgetall.assert_awaited_once_with(
        f"oauth:handoff:{code}",
    )

    redis.delete.assert_not_awaited()