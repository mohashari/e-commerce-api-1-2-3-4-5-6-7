"""Idempotent initial database seeding for demo storefront usage."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Category, Product, User
from app.security import hash_password


def seed_initial_data(db: Session) -> None:
    """Populate initial admin/customer accounts, categories, and sample products if empty."""
    settings = get_settings()
    if not settings.seed_demo_data:
        return

    _seed_users(db, settings)
    _seed_catalog(db)


def _seed_users(db: Session, settings) -> None:
    """Ensure default admin and demo customer accounts exist."""
    existing_users = db.scalar(select(func.count(User.id))) or 0
    if existing_users > 0:
        return

    admin = User(
        email=settings.admin_email.lower(),
        full_name="Store Administrator",
        hashed_password=hash_password(settings.admin_password),
        is_active=True,
        is_admin=True,
    )
    customer = User(
        email=settings.demo_customer_email.lower(),
        full_name="Alex Mercer",
        hashed_password=hash_password(settings.demo_customer_password),
        is_active=True,
        is_admin=False,
    )
    db.add_all([admin, customer])
    db.commit()


def _seed_catalog(db: Session) -> None:
    """Ensure sample categories and products exist when the catalog is empty."""
    existing_categories = db.scalar(select(func.count(Category.id))) or 0
    if existing_categories > 0:
        return

    categories = [
        Category(
            name="Electronics",
            slug="electronics",
            description="Precision audio gear, keyboards, and developer hardware.",
        ),
        Category(
            name="Home & Office",
            slug="home-office",
            description="Ergonomic desk accessories, lighting, and workspace essentials.",
        ),
        Category(
            name="Apparel",
            slug="apparel",
            description="Minimalist everyday wear crafted from breathable fabrics.",
        ),
        Category(
            name="Accessories",
            slug="accessories",
            description="Travel sleeves, insulated bottles, and modular carry gear.",
        ),
    ]
    db.add_all(categories)
    db.flush()

    cat_by_slug = {cat.slug: cat for cat in categories}

    products = [
        Product(
            name="Keychron K2 Pro Mechanical Keyboard",
            slug="keychron-k2-pro-mechanical-keyboard",
            sku="ELEC-KB-001",
            description="Wireless QMK/VIA mechanical keyboard with hot-swappable tactile switches and aluminum frame.",
            price_cents=11900,
            stock_quantity=25,
            image_url="/static/images/electronics.svg",
            is_active=True,
            category_id=cat_by_slug["electronics"].id,
        ),
        Product(
            name="Studio ANC Wireless Headphones",
            slug="studio-anc-wireless-headphones",
            sku="ELEC-HP-002",
            description="Over-ear hybrid active noise-cancelling headphones with 40-hour battery life and USB-C fast charge.",
            price_cents=18900,
            stock_quantity=18,
            image_url="/static/images/electronics.svg",
            is_active=True,
            category_id=cat_by_slug["electronics"].id,
        ),
        Product(
            name="4K USB-C Docking Hub",
            slug="4k-usb-c-docking-hub",
            sku="ELEC-HUB-003",
            description="10-in-1 anodized aluminum docking station with dual 4K HDMI, Gigabit Ethernet, and 100W PD.",
            price_cents=7900,
            stock_quantity=40,
            image_url="/static/images/electronics.svg",
            is_active=True,
            category_id=cat_by_slug["electronics"].id,
        ),
        Product(
            name="Architect LED Desk Light Bar",
            slug="architect-led-desk-light-bar",
            sku="HOME-LMP-004",
            description="Asymmetric glare-free monitor light bar with stepless color temperature dimming (2700K-6500K).",
            price_cents=5400,
            stock_quantity=32,
            image_url="/static/images/home-office.svg",
            is_active=True,
            category_id=cat_by_slug["home-office"].id,
        ),
        Product(
            name="Walnut & Felt Desk Mat",
            slug="walnut-felt-desk-mat",
            sku="HOME-MAT-005",
            description="Extra-wide merino wool felt desk pad designed for quiet mouse tracking and wrist comfort.",
            price_cents=3900,
            stock_quantity=45,
            image_url="/static/images/home-office.svg",
            is_active=True,
            category_id=cat_by_slug["home-office"].id,
        ),
        Product(
            name="Heavyweight Organic Cotton Hoodie",
            slug="heavyweight-organic-cotton-hoodie",
            sku="APP-HD-006",
            description="420gsm combed organic cotton pullover hoodie in matte charcoal with double-lined hood.",
            price_cents=6800,
            stock_quantity=30,
            image_url="/static/images/apparel.svg",
            is_active=True,
            category_id=cat_by_slug["apparel"].id,
        ),
        Product(
            name="Insulated Titanium Travel Tumbler",
            slug="insulated-titanium-travel-tumbler",
            sku="ACC-TMB-007",
            description="Double-walled vacuum insulated 500ml tumbler that keeps beverages hot for 12h or cold for 24h.",
            price_cents=3400,
            stock_quantity=50,
            image_url="/static/images/accessories.svg",
            is_active=True,
            category_id=cat_by_slug["accessories"].id,
        ),
        Product(
            name="Weatherproof Tech Organizer Pouch",
            slug="weatherproof-tech-organizer-pouch",
            sku="ACC-PCH-008",
            description="Ripstop nylon cable and charger organizer with elastic loops and YKK AquaGuard zipper.",
            price_cents=2900,
            stock_quantity=60,
            image_url="/static/images/accessories.svg",
            is_active=True,
            category_id=cat_by_slug["accessories"].id,
        ),
    ]
    db.add_all(products)
    db.commit()
