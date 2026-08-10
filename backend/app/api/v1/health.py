from fastapi import APIRouter


router = APIRouter(
    prefix="/health",
    tags=["Health"],
)


@router.get(
    "",
    summary="Check API health",
    description="Returns the current health status of the DevPilot API.",
)
async def health_check() -> dict[str, str]:
    """Return the health status of the API."""

    return {
        "status": "ok",
        "service": "DevPilot API",
    }