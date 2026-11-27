"""Order checkout, history, and fulfillment management API endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import OrderStatus, User
from app.schemas import OrderCreate, OrderListResponse, OrderResponse, OrderStatusUpdate
from app.security import get_current_admin_user, get_current_user
from app.services import order_service

router = APIRouter(prefix="/api/v1/orders", tags=["Orders"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def checkout(
    payload: OrderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """Checkout the current cart and create a confirmed order."""
    order = order_service.checkout_cart(db, current_user, payload)
    return OrderResponse.model_validate(order)


@router.get("", response_model=OrderListResponse)
def list_my_orders(
    status_filter: OrderStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderListResponse:
    """List paginated orders placed by the authenticated user."""
    return order_service.list_orders(
        db,
        user_id=current_user.id,
        status=status_filter,
        page=page,
        page_size=page_size,
    )


@router.get("/all", response_model=OrderListResponse)
def list_all_orders(
    status_filter: OrderStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
) -> OrderListResponse:
    """List all customer orders across the store (admin only)."""
    return order_service.list_orders(
        db,
        user_id=None,
        status=status_filter,
        page=page,
        page_size=page_size,
    )


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """Retrieve a single order by ID (owner or admin)."""
    order = order_service.get_order_by_id(db, order_id, requester=current_user)
    return OrderResponse.model_validate(order)


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """Cancel a pending order and restore product stock levels."""
    order = order_service.cancel_user_order(db, order_id, requester=current_user)
    return OrderResponse.model_validate(order)


@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    _admin: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    """Transition an order's fulfillment status (admin only)."""
    order = order_service.update_order_status(db, order_id, payload.status)
    return OrderResponse.model_validate(order)
