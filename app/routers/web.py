"""Fullstack web UI and service health routes."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import __version__
from app.config import get_settings
from app.database import get_db
from app.schemas import HealthResponse
from app.services import catalog_service

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(tags=["Storefront & Health"])


@router.get("/", response_class=HTMLResponse, include_in_schema=False)
def storefront(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    """Serve the fullstack PyShop web storefront."""
    settings = get_settings()
    categories = catalog_service.list_categories(db)
    initial_catalog = catalog_service.list_products(db, page=1, page_size=12)
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "app_name": settings.app_name,
            "version": __version__,
            "categories": categories,
            "initial_products": initial_catalog.items,
            "demo_customer_email": settings.demo_customer_email,
            "demo_customer_password": settings.demo_customer_password,
            "admin_email": settings.admin_email,
            "admin_password": settings.admin_password,
        },
    )


@router.get("/health", response_model=HealthResponse)
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Verify API and database availability."""
    settings = get_settings()
    db.execute(text("SELECT 1"))
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=__version__,
        database="connected",
    )
