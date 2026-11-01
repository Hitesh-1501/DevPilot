import hashlib
import json

from redis.asyncio import Redis

from app.core.redis import redis_client


class OAuthStateService:
    """Manage temporary OAuth state values."""

    KEY_PREFIX = "oauth:state:"
    STATE_TTL_SECONDS = 600

    _CONSUME_SCRIPT = """
local value = redis.call('GET', KEYS[1])
if not value then
    return nil
end
local decoded = cjson.decode(value)
if decoded['binding'] ~= ARGV[1] then
    return nil
end
redis.call('DEL', KEYS[1])
return value
"""

    def __init__(self, redis: Redis = redis_client) -> None:
        self.redis = redis

    @staticmethod
    def _binding_digest(browser_binding: str) -> str:
        return hashlib.sha256(browser_binding.encode("utf-8")).hexdigest()

    async def store_state(
        self,
        state: str,
        browser_binding: str,
        *,
        purpose: str = "identity",
        user_id: str | None = None,
        github_id: int | None = None,
    ) -> None:
        """Store a browser-bound OAuth state for a short period."""

        key = f"{self.KEY_PREFIX}{state}"

        stored = await self.redis.set(
            key,
            json.dumps(
                {
                    "binding": self._binding_digest(browser_binding),
                    "purpose": purpose,
                    "user_id": user_id,
                    "github_id": github_id,
                },
                separators=(",", ":"),
                sort_keys=True,
            ),
            ex=self.STATE_TTL_SECONDS,
            nx=True,
        )

        if not stored:
            raise RuntimeError("OAuth state collision.")

    async def validate_and_consume_state(
        self,
        state: str,
        browser_binding: str,
    ) -> bool:
        """Atomically validate and consume a browser-bound OAuth state."""

        key = f"{self.KEY_PREFIX}{state}"


        result = await self.consume_state(state, browser_binding)
        return result is not None

    async def consume_state(self, state: str, browser_binding: str) -> dict[str, object] | None:
        key = f"{self.KEY_PREFIX}{state}"
        result = await self.redis.eval(
            self._CONSUME_SCRIPT,
            1,
            key,
            self._binding_digest(browser_binding),
        )
        if result is None:
            return None
        if isinstance(result, bytes):
            result = result.decode("utf-8")
        parsed = json.loads(result)
        return parsed if isinstance(parsed, dict) else None
