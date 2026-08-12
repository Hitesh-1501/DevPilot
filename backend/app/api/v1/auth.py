from fastapi import APIRouter

from app.api.dependencies import CurrentUser
from app.models.user import User


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.get(
    "/me",
    summary="Get current authenticated user",
)
async def get_current_user_profile(
    current_user: CurrentUser,
) -> User:
    """Return the currently authenticated user."""

    return current_user