"""Persistent shopping cart business logic."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.exceptions import BadRequestError, NotFoundError
from app.models import CartItem, Product
from app.schemas import CartItemResponse, CartResponse


def _serialize_cart(items: list[CartItem]) -> CartResponse:
    """Transform ORM CartItem records into a CartResponse with computed totals."""
    serialized_items: list[CartItemResponse] = []
    subtotal_cents = 0
    total_items = 0

    for item in items:
        product = item.product
        line_subtotal = product.price_cents * item.quantity
        subtotal_cents += line_subtotal
        total_items += item.quantity
        serialized_items.append(
            CartItemResponse(
                id=item.id,
                product_id=product.id,
                product_name=product.name,
                product_slug=product.slug,
                product_sku=product.sku,
                image_url=product.image_url,
                unit_price_cents=product.price_cents,
                stock_quantity=product.stock_quantity,
                quantity=item.quantity,
                subtotal_cents=line_subtotal,
            )
        )

    return CartResponse(
        items=serialized_items,
        total_items=total_items,
        subtotal_cents=subtotal_cents,
    )


def get_cart(db: Session, user_id: int) -> CartResponse:
    """Return the user's current shopping cart with computed totals."""
    items = list(
        db.scalars(
            select(CartItem)
            .options(selectinload(CartItem.product))
            .where(CartItem.user_id == user_id)
            .order_by(CartItem.created_at.asc())
        )
    )
    return _serialize_cart(items)


def _get_purchasable_product(db: Session, product_id: int) -> Product:
    """Fetch an active product available for purchase."""
    product = db.scalar(select(Product).where(Product.id == product_id))
    if product is None or not product.is_active:
        raise NotFoundError(f"Product {product_id} is unavailable.")
    return product


def add_to_cart(db: Session, user_id: int, product_id: int, quantity: int) -> CartResponse:
    """Add a product to the user's cart or increment an existing cart line."""
    product = _get_purchasable_product(db, product_id)
    existing = db.scalar(
        select(CartItem).where(CartItem.user_id == user_id, CartItem.product_id == product_id)
    )

    desired_quantity = quantity + (existing.quantity if existing is not None else 0)
    if desired_quantity > product.stock_quantity:
        raise BadRequestError(
            f"Only {product.stock_quantity} unit(s) of '{product.name}' are available in stock."
        )

    if existing is None:
        db.add(CartItem(user_id=user_id, product_id=product_id, quantity=quantity))
    else:
        existing.quantity = desired_quantity

    db.commit()
    return get_cart(db, user_id)


def update_cart_item(db: Session, user_id: int, product_id: int, quantity: int) -> CartResponse:
    """Set the exact quantity of an item in the user's cart."""
    product = _get_purchasable_product(db, product_id)
    item = db.scalar(
        select(CartItem).where(CartItem.user_id == user_id, CartItem.product_id == product_id)
    )
    if item is None:
        raise NotFoundError(f"Product {product_id} is not in your cart.")

    if quantity > product.stock_quantity:
        raise BadRequestError(
            f"Only {product.stock_quantity} unit(s) of '{product.name}' are available in stock."
        )

    item.quantity = quantity
    db.commit()
    return get_cart(db, user_id)


def remove_from_cart(db: Session, user_id: int, product_id: int) -> CartResponse:
    """Remove a single product from the user's cart."""
    item = db.scalar(
        select(CartItem).where(CartItem.user_id == user_id, CartItem.product_id == product_id)
    )
    if item is None:
        raise NotFoundError(f"Product {product_id} is not in your cart.")

    db.delete(item)
    db.commit()
    return get_cart(db, user_id)


def clear_cart(db: Session, user_id: int) -> CartResponse:
    """Remove all items from the user's cart."""
    db.execute(delete(CartItem).where(CartItem.user_id == user_id))
    db.commit()
    return CartResponse(items=[], total_items=0, subtotal_cents=0)
