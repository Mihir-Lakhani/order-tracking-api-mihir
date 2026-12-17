import logging
from collections.abc import Mapping
from contextvars import ContextVar
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)
request_id_context: ContextVar[str] = ContextVar("request_id", default="-")


class OrderNotFound(Exception):
    def __init__(self, order_id: str) -> None:
        self.order_id = order_id
        super().__init__(f"Order {order_id} not found")


class InvalidOrderState(Exception):
    def __init__(self, order_id: str, state: str) -> None:
        self.order_id = order_id
        self.state = state
        super().__init__(f"Order {order_id} cannot be cancelled while {state}")


def _error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, str]] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    error: dict[str, Any] = {
        "code": code,
        "message": message,
        "request_id": request_id_context.get(),
    }

    if details is not None:
        error["details"] = details

    return JSONResponse(
        status_code=status_code,
        content={"error": error},
        headers=headers,
    )


async def order_not_found_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    assert isinstance(exc, OrderNotFound)
    return _error_response(
        status_code=404,
        code="ORDER_NOT_FOUND",
        message=str(exc),
    )


async def invalid_order_state_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    assert isinstance(exc, InvalidOrderState)
    return _error_response(
        status_code=409,
        code="INVALID_ORDER_STATE",
        message=str(exc),
    )


async def http_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    error_codes = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        409: "CONFLICT",
    }
    code = error_codes.get(exc.status_code, "HTTP_ERROR")
    message = exc.detail if isinstance(exc.detail, str) else "Request failed"

    return _error_response(
        status_code=exc.status_code,
        code=code,
        message=message,
        headers=exc.headers,
    )


async def validation_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    details: list[dict[str, str]] = []

    for validation_error in exc.errors():
        location = validation_error.get("loc", ())
        if location and location[0] in {"body", "query", "path", "header", "cookie"}:
            location = location[1:]

        field = ".".join(str(part) for part in location) or "request"
        details.append(
            {
                "field": field,
                "issue": str(validation_error["msg"]),
            }
        )

    return _error_response(
        status_code=422,
        code="VALIDATION_ERROR",
        message="Request validation failed",
        details=details,
    )


async def unexpected_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    logger.error(
        "request_id=%s Unhandled exception while processing request",
        request_id_context.get(),
        exc_info=(type(exc), exc, exc.__traceback__),
    )

    return _error_response(
        status_code=500,
        code="INTERNAL",
        message="Internal server error",
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(OrderNotFound, order_not_found_handler)
    app.add_exception_handler(InvalidOrderState, invalid_order_state_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unexpected_exception_handler)
