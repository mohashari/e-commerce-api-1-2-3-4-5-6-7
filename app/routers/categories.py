"""Category management API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import CategoryCreate, CategoryResponse, CategoryUpdate
from app.security import get_current_admin_user
from app.services import catalog_service

router = APIRouter(prefix="/api/v1/categories", tags=["Categories"])


@router.get("", response_model=list[CategoryResponse])
def list_categories(db: Session = Depends(get_db)) -> list[CategoryResponse]:
    """List all product categories sorted alphabetically."""
    categories = catalog_service.list_categories(db)
    return [CategoryResponse.model_validate(cat) for cat in categories]


@router.get("/{category_id}", response_model=CategoryResponse)
def get_category(category_id: int, db: Session = Depends(get_db)) -> CategoryResponse:
    """Retrieve a single category by ID."""
    return CategoryResponse.model_validate(catalog_service.get_category(db, category_id))


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin_user),
) -> CategoryResponse:
    """Create a new category (admin only)."""
    return CategoryResponse.model_validate(catalog_service.create_category(db, payload))


@router.patch("/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin_user),
) -> CategoryResponse:
    """Update an existing category (admin only)."""
    return CategoryResponse.model_validate(catalog_service.update_category(db, category_id, payload))


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin_user),
) -> Response:
    """Delete an empty category (admin only)."""
    catalog_service.delete_category(db, category_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
