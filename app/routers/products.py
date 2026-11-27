"""Product catalog API endpoints."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.exceptions import NotFoundError
from app.models import User
from app.schemas import ProductCreate, ProductListResponse, ProductResponse, ProductUpdate
from app.security import get_current_admin_user, get_optional_user
from app.services import catalog_service

router = APIRouter(prefix="/api/v1/products", tags=["Products"])


@router.get("", response_model=ProductListResponse)
def list_products(
    search: str | None = Query(default=None, max_length=120),
    category: str | None = Query(default=None, description="Filter by category slug"),
    category_id: int | None = Query(default=None, gt=0),
    min_price_cents: int | None = Query(default=None, ge=0),
    max_price_cents: int | None = Query(default=None, ge=0),
    in_stock_only: bool = Query(default=False),
    include_inactive: bool = Query(default=False),
    sort: Literal["newest", "price_asc", "price_desc", "name_asc"] = Query(default="newest"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> ProductListResponse:
    """Search, filter, sort, and paginate storefront products."""
    allow_inactive = bool(include_inactive and current_user is not None and current_user.is_admin)
    return catalog_service.list_products(
        db,
        search=search,
        category_slug=category,
        category_id=category_id,
        min_price_cents=min_price_cents,
        max_price_cents=max_price_cents,
        in_stock_only=in_stock_only,
        include_inactive=allow_inactive,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/{identifier}", response_model=ProductResponse)
def get_product(
    identifier: str,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_user),
) -> ProductResponse:
    """Retrieve a single product by numeric ID or URL slug."""
    product = catalog_service.get_product_by_identifier(db, identifier)
    if not product.is_active and (current_user is None or not current_user.is_admin):
        raise NotFoundError(f"Product '{identifier}' was not found.")
    return ProductResponse.model_validate(product)


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin_user),
) -> ProductResponse:
    """Create a new product in the catalog (admin only)."""
    return ProductResponse.model_validate(catalog_service.create_product(db, payload))


@router.patch("/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin_user),
) -> ProductResponse:
    """Update product pricing, inventory, or metadata (admin only)."""
    return ProductResponse.model_validate(catalog_service.update_product(db, product_id, payload))


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin_user),
) -> Response:
    """Delete a product from the catalog (admin only)."""
    catalog_service.delete_product(db, product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
