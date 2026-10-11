import hashlib

from redis.asyncio import Redis

from app.core.redis import redis_client


class OAuthStateService:
    """Manage temporary OAuth state values."""

    KEY_PREFIX = "oauth:state:"
    STATE_TTL_SECONDS = 600

    _CONSUME_SCRIPT = """
local value = redis.call('GET', KEYS[1])
if not value then
    return 0
end
if value ~= ARGV[1] then
    return -1
end
redis.call('DEL', KEYS[1])
return 1
"""

    def __init__(self, redis: Redis = redis_client) -> None:
        self.redis = redis

    @staticmethod
    def _binding_digest(browser_binding: str) -> str:
        return hashlib.sha256(browser_binding.encode("utf-8")).hexdigest()

    async def store_state(self, state: str, browser_binding: str) -> None:
        """Store a browser-bound OAuth state for a short period."""

        key = f"{self.KEY_PREFIX}{state}"

        stored = await self.redis.set(
            key,
            self._binding_digest(browser_binding),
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


        result = await self.redis.eval(
            self._CONSUME_SCRIPT,
            1,
            key,
            self._binding_digest(browser_binding),
        )

        return result == 1
