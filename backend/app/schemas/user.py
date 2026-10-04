from datetime import datetime
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class UserResponse(BaseModel):
    """Public user information returned by the API.

    ``name`` and ``last_login_at`` existed before but never matched the
    ``User`` model (which has ``username`` / ``last_login``), so they
    were always ``null``. They now read the real columns, so existing
    clients keep working and finally get real values.
    """

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: UUID
    email: str
    username: str
    name: str | None = Field(
        default=None,
        validation_alias=AliasChoices("name", "username"),
    )
    avatar_url: str | None = None
    created_at: datetime
    last_login_at: datetime | None = Field(
        default=None,
        validation_alias=AliasChoices("last_login_at", "last_login"),
    )

    # Not a column on User - filled in by the /auth/me endpoint from the
    # database. True once this user has saved a project configuration
    # for one of their repositories, i.e. they already completed
    # onboarding and shouldn't be sent through it again.
    onboarding_completed: bool = False
