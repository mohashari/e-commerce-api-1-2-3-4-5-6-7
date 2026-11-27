"""Shopping cart API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import CartItemAdd, CartItemUpdate, CartResponse
from app.security import get_current_user
from app.services import cart_service

router = APIRouter(prefix="/api/v1/cart", tags=["Shopping Cart"])


@router.get("", response_model=CartResponse)
def get_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    """Get the authenticated user's persistent shopping cart."""
    return cart_service.get_cart(db, current_user.id)


@router.post("/items", response_model=CartResponse, status_code=status.HTTP_201_CREATED)
def add_cart_item(
    payload: CartItemAdd,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    """Add a product to the shopping cart or increment its quantity."""
    return cart_service.add_to_cart(db, current_user.id, payload.product_id, payload.quantity)


@router.patch("/items/{product_id}", response_model=CartResponse)
def update_cart_item(
    product_id: int,
    payload: CartItemUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    """Set the exact quantity of an item in the shopping cart."""
    return cart_service.update_cart_item(db, current_user.id, product_id, payload.quantity)


@router.delete("/items/{product_id}", response_model=CartResponse)
def remove_cart_item(
    product_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    """Remove a specific product from the shopping cart."""
    return cart_service.remove_from_cart(db, current_user.id, product_id)


@router.delete("", response_model=CartResponse)
def clear_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    """Remove all items from the shopping cart."""
    return cart_service.clear_cart(db, current_user.id)
