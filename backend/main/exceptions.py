from fastapi import Request
from fastapi.responses import JSONResponse

from main.logging_config import logger


async def unexpected_exception_handler(
    request: Request,
    exc: Exception
):

    logger.error(
        "Unhandled error: %s %s",
        request.method,
        request.url.path,
        exc_info=(type(exc), exc, exc.__traceback__)
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": "An unexpected server error occurred."
        }
    )