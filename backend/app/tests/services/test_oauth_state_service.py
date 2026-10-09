from unittest.mock import AsyncMock

import pytest

from app.services.oauth_state_service import OAuthStateService


@pytest.mark.asyncio
async def test_state_is_stored_with_browser_binding_digest():
    redis = AsyncMock()
    redis.set.return_value = True
    service = OAuthStateService(redis)

    await service.store_state("state", "browser-binding")

    redis.set.assert_awaited_once_with(
        "oauth:state:state",
        service._binding_digest("browser-binding"),
        ex=600,
        nx=True,
    )


@pytest.mark.asyncio
async def test_state_is_consumed_atomically_only_for_bound_browser():
    redis = AsyncMock()
    redis.eval.side_effect = [-1, 1, 0]
    service = OAuthStateService(redis)

    assert not await service.validate_and_consume_state("state", "wrong")
    assert await service.validate_and_consume_state("state", "right")
    assert not await service.validate_and_consume_state("state", "right")

    assert redis.eval.await_count == 3
