import logging
import time

from fastapi import Request


logger = logging.getLogger("app.request")


async def request_logging_middleware(
    request: Request,
    call_next,
):
    """Log HTTP request information and execution time."""

    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        duration_ms = (time.perf_counter() - start_time) * 1000

        logger.info(
            "%s %s | status=%s | duration=%.2fms",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )

        return response

    except Exception:
        duration_ms = (time.perf_counter() - start_time) * 1000

        logger.exception(
            "%s %s | status=500 | duration=%.2fms",
            request.method,
            request.url.path,
            duration_ms,
        )

        raise