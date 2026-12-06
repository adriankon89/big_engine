import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    BadRequestException,
    NoPermissionException,
    SellerAccountLimitExceededError,
    UserAlreadyExistsError,
    UserNotFoundError,
)

logger: logging.Logger = logging.getLogger(__name__)


def log_client_error(request: Request, status_code: int) -> None:
    logger.warning(
        "HTTP %s %s returned status %s",
        request.method,
        request.url.path,
        status_code,
    )


async def custom_404_handler(request: Request, exc: Exception) -> JSONResponse:
    log_client_error(request, status.HTTP_404_NOT_FOUND)
    return JSONResponse(
        status_code=404,
        content={
            "success": False,
            "message": "Podany zasób lub punkt końcowy nie istnieje.",
            "path": request.url.path,
        },
    )


async def user_already_exists_handler(request: Request, exc: Exception) -> JSONResponse:
    log_client_error(request, status.HTTP_409_CONFLICT)
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)}
    )


async def seller_account_limit_handler(
    request: Request, exc: SellerAccountLimitExceededError
) -> JSONResponse:
    log_client_error(request, status.HTTP_409_CONFLICT)
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)}
    )


async def user_not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    log_client_error(request, status.HTTP_404_NOT_FOUND)
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)}
    )


async def bad_request_handler(request: Request, exc: Exception) -> JSONResponse:
    log_client_error(request, status.HTTP_400_BAD_REQUEST)
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST, content={"detail": str(exc)}
    )


async def permission_denied_handler(request: Request, exc: Exception) -> JSONResponse:
    log_client_error(request, status.HTTP_403_FORBIDDEN)
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN, content={"detail": str(exc)}
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(404, custom_404_handler)
    app.add_exception_handler(BadRequestException, bad_request_handler)
    app.add_exception_handler(UserAlreadyExistsError, user_already_exists_handler)
    app.add_exception_handler(
        SellerAccountLimitExceededError, seller_account_limit_handler
    )
    app.add_exception_handler(UserNotFoundError, user_not_found_handler)
    app.add_exception_handler(NoPermissionException, permission_denied_handler)
