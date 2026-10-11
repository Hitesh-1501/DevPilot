import asyncio
import uuid

import pytest

from app.core.redis import redis_client
from app.services.oauth_handoff_service import OAuthHandoffService
from app.services.oauth_state_service import OAuthStateService


@pytest.mark.asyncio
async def test_handoff_can_be_consumed_only_once_under_concurrency():
    service = OAuthHandoffService(redis_client)
    code = await service.create_handoff(
        access_token=f"access-{uuid.uuid4()}",
        refresh_token="refresh",
        token_type="bearer",
        expires_in=1800,
    )

    results = await asyncio.gather(
        service.consume_handoff(code),
        service.consume_handoff(code),
    )

    assert sum(result is not None for result in results) == 1


@pytest.mark.asyncio
async def test_wrong_browser_does_not_consume_oauth_state():
    service = OAuthStateService(redis_client)
    state = f"state-{uuid.uuid4()}"
    await service.store_state(state, "right-browser")

    assert not await service.validate_and_consume_state(
        state, "wrong-browser"
    )
    assert await service.validate_and_consume_state(
        state, "right-browser"
    )
    assert not await service.validate_and_consume_state(
        state, "right-browser"
    )
