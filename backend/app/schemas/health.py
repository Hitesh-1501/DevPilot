from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response schema for the API health check."""
    status: str
    service: str