import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException

from tracking_api.config import Settings, get_settings
from tracking_api.repository import OrderRepository

_repository = OrderRepository()


def get_repository() -> OrderRepository:
    return _repository


def require_api_key(
        settings: Annotated[Settings, Depends(get_settings)],
        x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> None:
    if x_api_key not in settings.api_keys:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid API key",
        )