"""FastAPI application factory, lifecycle management, and CLI server entrypoint."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.config import get_settings
from app.database import SessionLocal, init_db
from app.exceptions import AppError
from app.routers import auth, cart, categories, orders, products, web
from app.seed import seed_initial_data

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize database schema and seed initial data on startup."""
    init_db()
    with SessionLocal() as db:
        seed_initial_data(db)
    yield


def create_app() -> FastAPI:
    """Construct and configure the FastAPI fullstack application."""
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=(
            "A complete, modular fullstack e-commerce API and storefront built with "
            "FastAPI, SQLAlchemy 2.0, and Jinja2."
        ),
        lifespan=lifespan,
    )

    @application.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    application.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    application.include_router(web.router)
    application.include_router(auth.router)
    application.include_router(categories.router)
    application.include_router(products.router)
    application.include_router(cart.router)
    application.include_router(orders.router)

    return application


app = create_app()


def run() -> None:
    """Run the Uvicorn ASGI server using configured host and port."""
    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )


if __name__ == "__main__":
    run()
