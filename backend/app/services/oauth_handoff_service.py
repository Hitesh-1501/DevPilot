import secrets

from redis.asyncio import Redis


class OAuthHandoffService:
    """Manage short-lived one-time OAuth handoff codes."""

    PREFIX = "oauth:handoff:"
    EXPIRE_SECONDS = 60

    _CREATE_SCRIPT = """
redis.call('HSET', KEYS[1],
    'access_token', ARGV[1],
    'refresh_token', ARGV[2],
    'token_type', ARGV[3],
    'expires_in', ARGV[4])
redis.call('EXPIRE', KEYS[1], ARGV[5])
return 1
"""

    _CONSUME_SCRIPT = """
local data = redis.call('HGETALL', KEYS[1])
if #data == 0 then
    return {}
end
redis.call('DEL', KEYS[1])
return data
"""

    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    async def create_handoff(
        self,
        access_token: str,
        refresh_token: str,
        token_type: str,
        expires_in: int,
    ) -> str:
        """Create a short-lived one-time OAuth handoff code."""

        code = secrets.token_urlsafe(32)

        key = f"{self.PREFIX}{code}"

        await self.redis.eval(
            self._CREATE_SCRIPT,
            1,
            key,
            access_token,
            refresh_token,
            token_type,
            str(expires_in),
            str(self.EXPIRE_SECONDS),
        )

        return code

    async def consume_handoff(
        self,
        code: str,
    ) -> dict[str, str] | None:
        """Retrieve and immediately delete a one-time handoff code."""

        key = f"{self.PREFIX}{code}"

        data = await self.redis.eval(
            self._CONSUME_SCRIPT,
            1,
            key,
        )

        if not data:
            return None

        return {
            str(data[index]): str(data[index + 1])
            for index in range(0, len(data), 2)
        }
