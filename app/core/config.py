"""Application configuration helpers."""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Final, List, Optional

from pydantic import BaseModel, Field


class Settings(BaseModel):
    app_name: str = "Chef API"
    app_version: str = "0.1.0"
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "super-secret-change-me")
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    jwt_access_token_expire_minutes: int = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "60")
    )
    cors_origins: List[str] = Field(
        default_factory=lambda: ["http://localhost:5173"]
    )
    gemini_api_key: Optional[str] = Field(
        default=os.getenv(
            "GEMINI_API_KEY",
            "AIzaSyCAEQNBTWY2yJ2UfCV3VD2QFKMbmFDahFI",
        )
    )
    gemini_model_name: str = Field(
        default=os.getenv("GEMINI_MODEL_NAME", "models/gemini-2.5-flash")
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


SETTINGS: Final[Settings] = get_settings()
