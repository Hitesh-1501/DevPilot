from typing import Annotated

import jwt
from fastapi import Depends, status
from app.core.exceptions import AuthenticationError
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_user_id_from_token
from app.database.session import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository


from app.services.auth_service import AuthService


security_scheme = HTTPBearer(
    auto_error=False,
)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        security_scheme
    ),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Return the authenticated DevPilot user."""

    if credentials is None:
        raise AuthenticationError(
            "Authentication credentials were not provided."
        )

    token = credentials.credentials

    try:
        user_id = get_user_id_from_token(token)
    except (ValueError, jwt.PyJWTError):
        raise AuthenticationError(
            "Invalid or expired authentication token."
        )

    repository = UserRepository(db)

    user = await repository.get_by_id(user_id)

    if user is None:
        raise AuthenticationError(
            "Authenticated user was not found."
        )

    return user

def get_auth_service(
    db: AsyncSession = Depends(get_db),
) -> AuthService:
    """Provide an authentication service instance."""

    return AuthService(db)


CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]

AuthServiceDependency = Annotated[
    AuthService,
    Depends(get_auth_service),
]