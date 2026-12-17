from typing import Annotated

from fastapi import Depends, Header, HTTPException

from tracking_api.config import Settings, get_settings


def require_api_key(
        settings: Annotated[Settings, Depends(get_settings)],
        x_api_key: Annotated[str | None, Header()] = None
) -> None:

    if x_api_key not in settings.api_keys:
        raise HTTPException(
            status_code=401,
            detail="api key not configured"
        )