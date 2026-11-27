"""Order checkout, lifecycle state transitions, and inventory restoration services."""

from __future__ import annotations

import math
import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from app.exceptions import BadRequestError, ForbiddenError, NotFoundError
from app.models import CartItem, Order, OrderItem, OrderStatus, Product, User
from app.schemas import OrderCreate, OrderListResponse, OrderResponse
from app.utils import utc_now

ALLOWED_STATUS_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PENDING: {OrderStatus.PAID, OrderStatus.CANCELLED},
    OrderStatus.PAID: {OrderStatus.SHIPPED, OrderStatus.CANCELLED},
    OrderStatus.SHIPPED: {OrderStatus.DELIVERED},
    OrderStatus.DELIVERED: set(),
    OrderStatus.CANCELLED: set(),
}


def _generate_order_number() -> str:
    """Generate a human-friendly unique order reference code."""
    stamp = utc_now().strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:6].upper()
    return f"ORD-{stamp}-{suffix}"


def checkout_cart(db: Session, user: User, payload: OrderCreate) -> Order:
    """Atomically convert the user's cart into a confirmed order and deduct inventory."""
    cart_items = list(
        db.scalars(
            select(CartItem)
            .options(selectinload(CartItem.product))
            .where(CartItem.user_id == user.id)
            .order_by(CartItem.created_at.asc())
        )
    )
    if not cart_items:
        raise BadRequestError("Your shopping cart is empty.")

    order_items: list[OrderItem] = []
    total_cents = 0

    for cart_item in cart_items:
        product = db.scalar(select(Product).where(Product.id == cart_item.product_id))
        if product is None or not product.is_active:
            raise BadRequestError(
                f"Product '{cart_item.product.name}' is no longer available for purchase."
            )
        if cart_item.quantity > product.stock_quantity:
            raise BadRequestError(
                f"Insufficient stock for '{product.name}'. Available: {product.stock_quantity}."
            )

        line_subtotal = product.price_cents * cart_item.quantity
        total_cents += line_subtotal
        product.stock_quantity -= cart_item.quantity

        order_items.append(
            OrderItem(
                product_id=product.id,
                product_name=product.name,
                product_sku=product.sku,
                unit_price_cents=product.price_cents,
                quantity=cart_item.quantity,
                subtotal_cents=line_subtotal,
            )
        )

    order = Order(
        order_number=_generate_order_number(),
        user_id=user.id,
        status=OrderStatus.PENDING,
        total_cents=total_cents,
        shipping_name=payload.shipping_name.strip(),
        shipping_address=payload.shipping_address.strip(),
        shipping_city=payload.shipping_city.strip(),
        shipping_postal_code=payload.shipping_postal_code.strip(),
        shipping_country=payload.shipping_country.strip(),
        payment_method=payload.payment_method,
        notes=payload.notes.strip(),
        items=order_items,
    )
    db.add(order)
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    db.commit()

    return get_order_by_id(db, order.id, requester=user)


def list_orders(
    db: Session,
    *,
    user_id: int | None = None,
    status: OrderStatus | None = None,
    page: int = 1,
    page_size: int = 10,
) -> OrderListResponse:
    """List paginated orders optionally scoped to a specific user or status."""
    stmt = select(Order).options(selectinload(Order.items))
    count_stmt = select(func.count(Order.id))

    if user_id is not None:
        stmt = stmt.where(Order.user_id == user_id)
        count_stmt = count_stmt.where(Order.user_id == user_id)

    if status is not None:
        stmt = stmt.where(Order.status == status)
        count_stmt = count_stmt.where(Order.status == status)

    total = db.scalar(count_stmt) or 0
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size

    orders = list(
        db.scalars(stmt.order_by(Order.created_at.desc(), Order.id.desc()).offset(offset).limit(page_size))
    )
    return OrderListResponse(
        items=[OrderResponse.model_validate(order) for order in orders],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_order_by_id(db: Session, order_id: int, requester: User) -> Order:
    """Fetch a single order, enforcing ownership unless the requester is an admin."""
    order = db.scalar(
        select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    )
    if order is None:
        raise NotFoundError(f"Order {order_id} was not found.")
    if not requester.is_admin and order.user_id != requester.id:
        raise ForbiddenError("You do not have permission to view this order.")
    return order


def _restore_order_inventory(db: Session, order: Order) -> None:
    """Restore product stock levels when an order is cancelled."""
    for item in order.items:
        if item.product_id is not None:
            product = db.scalar(select(Product).where(Product.id == item.product_id))
            if product is not None:
                product.stock_quantity += item.quantity


def _apply_status_transition(db: Session, order: Order, new_status: OrderStatus) -> Order:
    """Validate and execute an order status transition."""
    if new_status == order.status:
        return order

    allowed = ALLOWED_STATUS_TRANSITIONS[order.status]
    if new_status not in allowed:
        allowed_labels = ", ".join(s.value for s in sorted(allowed, key=lambda x: x.value)) or "none"
        raise BadRequestError(
            f"Cannot transition order from '{order.status.value}' to '{new_status.value}'. "
            f"Allowed transitions: {allowed_labels}."
        )

    if new_status == OrderStatus.CANCELLED:
        _restore_order_inventory(db, order)

    order.status = new_status
    db.commit()
    return db.scalar(
        select(Order).options(selectinload(Order.items)).where(Order.id == order.id)
    )  # type: ignore[return-value]


def cancel_user_order(db: Session, order_id: int, requester: User) -> Order:
    """Allow a customer to cancel their own pending order (or admin to cancel pending/paid)."""
    order = get_order_by_id(db, order_id, requester=requester)
    if not requester.is_admin and order.status != OrderStatus.PENDING:
        raise BadRequestError("Customers can only cancel orders while status is 'pending'.")
    return _apply_status_transition(db, order, OrderStatus.CANCELLED)


def update_order_status(db: Session, order_id: int, new_status: OrderStatus) -> Order:
    """Transition an order to a new status (administrator operation)."""
    order = db.scalar(
        select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
    )
    if order is None:
        raise NotFoundError(f"Order {order_id} was not found.")
    return _apply_status_transition(db, order, new_status)
