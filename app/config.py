"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    """Parse boolean environment variable strings consistently."""
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Immutable application settings."""

    app_name: str
    app_env: str
    debug: bool
    host: str
    port: int
    database_url: str
    secret_key: str
    jwt_algorithm: str
    access_token_expire_minutes: int
    seed_demo_data: bool
    admin_email: str
    admin_password: str
    demo_customer_email: str
    demo_customer_password: str


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings loaded from the environment."""
    return Settings(
        app_name=os.getenv("APP_NAME", "PyShop E-Commerce"),
        app_env=os.getenv("APP_ENV", "development"),
        debug=_parse_bool(os.getenv("DEBUG"), default=False),
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./pyshop.db"),
        secret_key=os.getenv(
            "SECRET_KEY",
            "pyshop-dev-secret-key-please-override-in-production-32bytes",
        ),
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
        access_token_expire_minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")),
        seed_demo_data=_parse_bool(os.getenv("SEED_DEMO_DATA"), default=True),
        admin_email=os.getenv("ADMIN_EMAIL", "admin@pyshop.dev"),
        admin_password=os.getenv("ADMIN_PASSWORD", "AdminPassword123!"),
        demo_customer_email=os.getenv("DEMO_CUSTOMER_EMAIL", "customer@pyshop.dev"),
        demo_customer_password=os.getenv("DEMO_CUSTOMER_PASSWORD", "CustomerPassword123!"),
    )
