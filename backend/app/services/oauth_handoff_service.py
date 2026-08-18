import secrets

from redis.asyncio import Redis


class OAuthHandoffService:
    """Manage short-lived one-time OAuth handoff codes."""

    PREFIX = "oauth:handoff:"
    EXPIRE_SECONDS = 60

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

        await self.redis.hset(
            key,
            mapping={
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": token_type,
                "expires_in": str(expires_in),
            },
        )

        await self.redis.expire(
            key,
            self.EXPIRE_SECONDS,
        )

        return code

    async def consume_handoff(
        self,
        code: str,
    ) -> dict[str, str] | None:
        """Retrieve and immediately delete a one-time handoff code."""

        key = f"{self.PREFIX}{code}"

        data = await self.redis.hgetall(key)

        if not data:
            return None

        await self.redis.delete(key)

        return data