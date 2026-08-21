from fastapi import APIRouter

from app.schemas.health import HealthResponse


router = APIRouter(
    prefix="/health",
    tags=["Health"],
)


@router.get(
    "",
    response_model=HealthResponse,
    status_code=200,
    summary="Check API health",
    description=(
        "Returns the current health status of the DevPilot API. "
        "This endpoint verifies that the FastAPI application is running."
    ),
    response_description="Current API health status.",
)
async def health_check() -> HealthResponse:
    """Return the health status of the DevPilot API."""

    return HealthResponse(
        status="ok",
        service="DevPilot API",
    )