from functools import lru_cache
from typing import Annotated

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra='ignore')

    api_keys: Annotated[list[str], Field(min_length=1)]
    courier_timeout_seconds: Annotated[float, Field(default=2, gt=0)]
    webhook_secret: Annotated[str | None, Field(min_length=1, default=None)]


@lru_cache
def get_settings() -> Settings:
    # Settings loads its required fields from environment variables or .env.
    return Settings()  # type: ignore[call-arg]
