from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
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
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    try:
        user_id = get_user_id_from_token(token)
    except (ValueError, jwt.PyJWTError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    repository = UserRepository(db)

    user = await repository.get_by_id(user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user was not found.",
            headers={"WWW-Authenticate": "Bearer"},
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