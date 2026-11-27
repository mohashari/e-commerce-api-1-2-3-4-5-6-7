"""Catalog services for categories and products."""

from __future__ import annotations

import math

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.exceptions import ConflictError, NotFoundError
from app.models import Category, Product
from app.schemas import (
    CategoryCreate,
    CategoryUpdate,
    ProductCreate,
    ProductListResponse,
    ProductResponse,
    ProductUpdate,
)
from app.utils import slugify


def list_categories(db: Session) -> list[Category]:
    """Return all categories ordered alphabetically by name."""
    return list(db.scalars(select(Category).order_by(Category.name.asc())).all())


def get_category(db: Session, category_id: int) -> Category:
    """Fetch a single category by primary key or raise NotFoundError."""
    category = db.scalar(select(Category).where(Category.id == category_id))
    if category is None:
        raise NotFoundError(f"Category {category_id} was not found.")
    return category


def create_category(db: Session, payload: CategoryCreate) -> Category:
    """Create a new product category with unique name and slug."""
    name = payload.name.strip()
    slug = slugify(payload.slug or name)

    duplicate = db.scalar(
        select(Category).where(or_(func.lower(Category.name) == name.lower(), Category.slug == slug))
    )
    if duplicate is not None:
        raise ConflictError("A category with this name or slug already exists.")

    category = Category(
        name=name,
        slug=slug,
        description=payload.description.strip(),
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def update_category(db: Session, category_id: int, payload: CategoryUpdate) -> Category:
    """Update an existing category's attributes."""
    category = get_category(db, category_id)

    new_name = payload.name.strip() if payload.name is not None else category.name
    new_slug = slugify(payload.slug) if payload.slug is not None else category.slug

    duplicate = db.scalar(
        select(Category).where(
            Category.id != category_id,
            or_(func.lower(Category.name) == new_name.lower(), Category.slug == new_slug),
        )
    )
    if duplicate is not None:
        raise ConflictError("Another category with this name or slug already exists.")

    category.name = new_name
    category.slug = new_slug
    if payload.description is not None:
        category.description = payload.description.strip()

    db.commit()
    db.refresh(category)
    return category


def delete_category(db: Session, category_id: int) -> None:
    """Delete a category if no products remain assigned to it."""
    category = get_category(db, category_id)
    product_count = db.scalar(
        select(func.count(Product.id)).where(Product.category_id == category_id)
    )
    if product_count and product_count > 0:
        raise ConflictError("Cannot delete a category that still contains products.")

    db.delete(category)
    db.commit()


def list_products(
    db: Session,
    *,
    search: str | None = None,
    category_slug: str | None = None,
    category_id: int | None = None,
    min_price_cents: int | None = None,
    max_price_cents: int | None = None,
    in_stock_only: bool = False,
    include_inactive: bool = False,
    sort: str = "newest",
    page: int = 1,
    page_size: int = 12,
) -> ProductListResponse:
    """Query products with filtering, sorting, and pagination."""
    stmt = select(Product).options(selectinload(Product.category))
    count_stmt = select(func.count(Product.id))

    filters = []
    if not include_inactive:
        filters.append(Product.is_active.is_(True))

    if search:
        term = f"%{search.strip()}%"
        filters.append(
            or_(
                Product.name.ilike(term),
                Product.description.ilike(term),
                Product.sku.ilike(term),
            )
        )

    if category_id is not None:
        filters.append(Product.category_id == category_id)

    if category_slug:
        stmt = stmt.join(Product.category)
        count_stmt = count_stmt.join(Product.category)
        filters.append(Category.slug == category_slug.strip().lower())

    if min_price_cents is not None:
        filters.append(Product.price_cents >= min_price_cents)

    if max_price_cents is not None:
        filters.append(Product.price_cents <= max_price_cents)

    if in_stock_only:
        filters.append(Product.stock_quantity > 0)

    for condition in filters:
        stmt = stmt.where(condition)
        count_stmt = count_stmt.where(condition)

    sort_mapping = {
        "newest": Product.created_at.desc(),
        "price_asc": Product.price_cents.asc(),
        "price_desc": Product.price_cents.desc(),
        "name_asc": Product.name.asc(),
    }
    order_clause = sort_mapping.get(sort, Product.created_at.desc())

    total = db.scalar(count_stmt) or 0
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    offset = (page - 1) * page_size

    products = list(
        db.scalars(stmt.order_by(order_clause, Product.id.desc()).offset(offset).limit(page_size))
    )
    return ProductListResponse(
        items=[ProductResponse.model_validate(item) for item in products],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_product_by_identifier(db: Session, identifier: int | str) -> Product:
    """Fetch a product by numeric ID or string slug."""
    stmt = select(Product).options(selectinload(Product.category))
    if isinstance(identifier, int) or (isinstance(identifier, str) and identifier.isdigit()):
        stmt = stmt.where(Product.id == int(identifier))
    else:
        stmt = stmt.where(Product.slug == str(identifier).strip().lower())

    product = db.scalar(stmt)
    if product is None:
        raise NotFoundError(f"Product '{identifier}' was not found.")
    return product


def create_product(db: Session, payload: ProductCreate) -> Product:
    """Create a new product after verifying category and uniqueness constraints."""
    get_category(db, payload.category_id)
    slug = slugify(payload.slug or payload.name)
    sku = payload.sku.strip().upper()

    duplicate = db.scalar(
        select(Product).where(or_(Product.slug == slug, Product.sku == sku))
    )
    if duplicate is not None:
        raise ConflictError("A product with this slug or SKU already exists.")

    product = Product(
        name=payload.name.strip(),
        slug=slug,
        sku=sku,
        description=payload.description.strip(),
        price_cents=payload.price_cents,
        stock_quantity=payload.stock_quantity,
        image_url=payload.image_url.strip(),
        is_active=payload.is_active,
        category_id=payload.category_id,
    )
    db.add(product)
    db.commit()
    return get_product_by_identifier(db, product.id)


def update_product(db: Session, product_id: int, payload: ProductUpdate) -> Product:
    """Apply partial updates to an existing product."""
    product = get_product_by_identifier(db, product_id)

    if payload.category_id is not None:
        get_category(db, payload.category_id)
        product.category_id = payload.category_id

    new_slug = slugify(payload.slug) if payload.slug is not None else product.slug
    new_sku = payload.sku.strip().upper() if payload.sku is not None else product.sku

    if new_slug != product.slug or new_sku != product.sku:
        duplicate = db.scalar(
            select(Product).where(
                Product.id != product_id,
                or_(Product.slug == new_slug, Product.sku == new_sku),
            )
        )
        if duplicate is not None:
            raise ConflictError("Another product with this slug or SKU already exists.")

    product.slug = new_slug
    product.sku = new_sku
    if payload.name is not None:
        product.name = payload.name.strip()
    if payload.description is not None:
        product.description = payload.description.strip()
    if payload.price_cents is not None:
        product.price_cents = payload.price_cents
    if payload.stock_quantity is not None:
        product.stock_quantity = payload.stock_quantity
    if payload.image_url is not None:
        product.image_url = payload.image_url.strip()
    if payload.is_active is not None:
        product.is_active = payload.is_active

    db.commit()
    return get_product_by_identifier(db, product.id)


def delete_product(db: Session, product_id: int) -> None:
    """Delete a product from the catalog."""
    product = get_product_by_identifier(db, product_id)
    db.delete(product)
    db.commit()
