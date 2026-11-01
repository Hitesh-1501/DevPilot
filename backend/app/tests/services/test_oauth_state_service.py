from unittest.mock import AsyncMock
import json

import pytest

from app.services.oauth_state_service import OAuthStateService


@pytest.mark.asyncio
async def test_state_is_stored_with_browser_binding_digest():
    redis = AsyncMock()
    redis.set.return_value = True
    service = OAuthStateService(redis)

    await service.store_state("state", "browser-binding")

    args, kwargs = redis.set.await_args
    assert args[0] == "oauth:state:state"
    assert json.loads(args[1]) == {
        "binding": service._binding_digest("browser-binding"),
        "github_id": None,
        "purpose": "identity",
        "user_id": None,
    }
    assert kwargs == {"ex": 600, "nx": True}


@pytest.mark.asyncio
async def test_state_is_consumed_atomically_only_for_bound_browser():
    redis = AsyncMock()
    service = OAuthStateService(redis)
    payload = json.dumps({"binding": service._binding_digest("right"), "purpose": "identity"})
    redis.eval.side_effect = [None, payload, None]

    assert not await service.validate_and_consume_state("state", "wrong")
    assert await service.validate_and_consume_state("state", "right")
    assert not await service.validate_and_consume_state("state", "right")

    assert redis.eval.await_count == 3


@pytest.mark.asyncio
async def test_private_state_preserves_user_purpose_and_github_identity():
    redis = AsyncMock()
    redis.set.return_value = True
    service = OAuthStateService(redis)

    await service.store_state(
        "private-state",
        "browser-binding",
        purpose="private_repository",
        user_id="user-id",
        github_id=1234,
    )

    payload = json.loads(redis.set.await_args.args[1])
    assert payload == {
        "binding": service._binding_digest("browser-binding"),
        "github_id": 1234,
        "purpose": "private_repository",
        "user_id": "user-id",
    }
