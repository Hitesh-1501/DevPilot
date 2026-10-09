import logging

from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.exceptions import AppException
from github.utils.exceptions import (
    GitHubAuthenticationError,
    GitHubConnectionError,
    GitHubError,
    GitHubNotFoundError,
    GitHubPermissionError,
    GitHubRateLimitError,
    GitHubServerError,
    GitHubValidationError,
)


logger = logging.getLogger(__name__)


async def github_exception_handler(
    request: Request,
    exc: GitHubError,
) -> JSONResponse:
    """Translate GitHub failures without exposing provider response bodies."""

    if isinstance(exc, GitHubAuthenticationError):
        status_code, code, message = (
            502,
            "GITHUB_AUTHENTICATION_FAILED",
            "GitHub access needs to be reconnected.",
        )
    elif isinstance(exc, GitHubPermissionError):
        status_code, code, message = (
            403,
            "GITHUB_PERMISSION_DENIED",
            "GitHub denied access to this repository.",
        )
    elif isinstance(exc, GitHubRateLimitError):
        status_code, code, message = (
            429,
            "GITHUB_RATE_LIMITED",
            "GitHub's rate limit was reached. Please try again later.",
        )
    elif isinstance(exc, GitHubNotFoundError):
        status_code, code, message = (
            404,
            "GITHUB_RESOURCE_NOT_FOUND",
            "The requested GitHub resource was not found.",
        )
    elif isinstance(exc, GitHubValidationError):
        status_code, code, message = (
            422,
            "GITHUB_VALIDATION_FAILED",
            "GitHub rejected the request.",
        )
    elif isinstance(exc, GitHubConnectionError):
        status_code, code, message = (
            503,
            "GITHUB_UNAVAILABLE",
            "DevPilot could not reach GitHub. Please try again.",
        )
    elif isinstance(exc, GitHubServerError):
        status_code, code, message = (
            502,
            "GITHUB_SERVER_ERROR",
            "GitHub could not complete the request.",
        )
    else:
        status_code, code, message = (
            502,
            "GITHUB_ERROR",
            "GitHub could not complete the request.",
        )

    logger.warning(
        "GitHub error | method=%s | path=%s | status=%s | code=%s",
        request.method,
        request.url.path,
        status_code,
        code,
    )
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
    )


async def app_exception_handler(
    request: Request,
    exc: AppException,
) -> JSONResponse:
    """Handle known application exceptions."""

    logger.warning(
        "Application error | method=%s | path=%s | "
        "status=%s | code=%s | message=%s",
        request.method,
        request.url.path,
        exc.status_code,
        exc.code,
        exc.message,
    )

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
            }
        },
    )


async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Handle unexpected application exceptions."""

    logger.exception(
        "Unhandled exception | method=%s | path=%s",
        request.method,
        request.url.path,
    )

    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred.",
            }
        },
    )
