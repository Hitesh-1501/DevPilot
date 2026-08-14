from app.core.redis import redis_client


class OAuthStateService:
    """Manage temporary OAuth state values."""

    KEY_PREFIX = "oauth:state:"
    STATE_TTL_SECONDS = 300

    async def store_state(self, state: str) -> None:
        """Store OAuth state for a short period."""

        key = f"{self.KEY_PREFIX}{state}"

        await redis_client.set(
            key,
            "valid",
            ex=self.STATE_TTL_SECONDS,
        )

    async def validate_and_consume_state(
        self,
        state: str,
    ) -> bool:
        """Validate and consume an OAuth state."""

        key = f"{self.KEY_PREFIX}{state}"

        print(f"OAuth state received: {state}")

        exists = await redis_client.exists(key)

        print(f"OAuth state exists: {exists}")

        if not exists:
            return False

        await redis_client.delete(key)

        return True