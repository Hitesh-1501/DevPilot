from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Response schema for the API health check."""

    status: str = Field(
        ...,
        description="Current API health status.",
        examples=["ok"],
    )

    service: str = Field(
        ...,
        description="Name of the backend service.",
        examples=["DevPilot API"],
    )