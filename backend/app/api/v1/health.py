from fastapi import APIRouter

from app.core.exceptions import AppException
from app.schemas.health import HealthResponse


router = APIRouter(
    prefix="/health",
    tags=["Health"],
)


@router.get(
    "",
    response_model=HealthResponse,
    summary="Check API health",
    description="Returns the current health status of the DevPilot API.",
)
async def health_check() -> HealthResponse:
    """Return the health status of the DevPilot API."""

    return HealthResponse(
        status="ok",
        service="DevPilot API",
    )

