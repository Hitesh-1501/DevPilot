from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Details describing an API error."""

    code: str = Field(
        ...,
        description="Machine-readable error code.",
    )

    message: str = Field(
        ...,
        description="Human-readable error message.",
    )


class ErrorResponse(BaseModel):
    """Standard API error response."""

    error: ErrorDetail