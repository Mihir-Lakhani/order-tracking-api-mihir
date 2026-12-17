import asyncio
from typing import Annotated

import httpx
from fastapi import Depends, Header, HTTPException, Request

from tracking_api.config import Settings, get_settings
from tracking_api.repository import OrderRepository

_repository = OrderRepository()


def get_repository() -> OrderRepository:
    return _repository


def get_http_client(request: Request) -> httpx.AsyncClient:
    return request.app.state.http_client


def get_courier_semaphore(request: Request) -> asyncio.Semaphore:
    return request.app.state.courier_semaphore


def require_api_key(
    settings: Annotated[Settings, Depends(get_settings)],
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> None:
    if x_api_key not in settings.api_keys:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid API key",
        )
