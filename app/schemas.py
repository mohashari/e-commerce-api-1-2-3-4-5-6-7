"""Pydantic v2 schemas for API request validation and response serialization."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, computed_field

from app.models import OrderStatus
from app.utils import format_cents


class HealthResponse(BaseModel):
    """Service health probe payload."""

    status: str
    app_name: str
    version: str
    database: str


class UserRegister(BaseModel):
    """Payload for creating a new customer account."""

    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    """Credentials for authenticating an existing user."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    """Public representation of a user account."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    is_active: bool
    is_admin: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """Bearer access token returned upon login or registration."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class CategoryCreate(BaseModel):
    """Payload for creating a product category."""

    name: str = Field(min_length=2, max_length=100)
    slug: str | None = Field(default=None, min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)


class CategoryUpdate(BaseModel):
    """Payload for updating an existing category."""

    name: str | None = Field(default=None, min_length=2, max_length=100)
    slug: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)


class CategoryResponse(BaseModel):
    """Serialized category resource."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str
    created_at: datetime


class ProductCreate(BaseModel):
    """Payload for creating a new product in the catalog."""

    name: str = Field(min_length=2, max_length=180)
    slug: str | None = Field(default=None, min_length=2, max_length=200)
    sku: str = Field(min_length=2, max_length=64)
    description: str = Field(default="", max_length=4000)
    price_cents: int = Field(ge=0)
    stock_quantity: int = Field(default=0, ge=0)
    image_url: str = Field(default="", max_length=500)
    is_active: bool = True
    category_id: int = Field(gt=0)


class ProductUpdate(BaseModel):
    """Payload for partially updating a product."""

    name: str | None = Field(default=None, min_length=2, max_length=180)
    slug: str | None = Field(default=None, min_length=2, max_length=200)
    sku: str | None = Field(default=None, min_length=2, max_length=64)
    description: str | None = Field(default=None, max_length=4000)
    price_cents: int | None = Field(default=None, ge=0)
    stock_quantity: int | None = Field(default=None, ge=0)
    image_url: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None
    category_id: int | None = Field(default=None, gt=0)


class ProductResponse(BaseModel):
    """Serialized product resource with nested category details."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    sku: str
    description: str
    price_cents: int
    stock_quantity: int
    image_url: str
    is_active: bool
    category_id: int
    category: CategoryResponse | None = None
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def price_display(self) -> str:
        """Return formatted USD price string."""
        return format_cents(self.price_cents)


class ProductListResponse(BaseModel):
    """Paginated product catalog listing."""

    items: list[ProductResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class CartItemAdd(BaseModel):
    """Payload to add a product to the authenticated user's cart."""

    product_id: int = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=100)


class CartItemUpdate(BaseModel):
    """Payload to set the exact quantity of a cart line item."""

    quantity: int = Field(ge=1, le=100)


class CartItemResponse(BaseModel):
    """Serialized cart line item with live product summary and subtotal."""

    id: int
    product_id: int
    product_name: str
    product_slug: str
    product_sku: str
    image_url: str
    unit_price_cents: int
    stock_quantity: int
    quantity: int
    subtotal_cents: int

    @computed_field
    @property
    def unit_price_display(self) -> str:
        """Return formatted unit price."""
        return format_cents(self.unit_price_cents)

    @computed_field
    @property
    def subtotal_display(self) -> str:
        """Return formatted line subtotal."""
        return format_cents(self.subtotal_cents)


class CartResponse(BaseModel):
    """Serialized shopping cart summary."""

    items: list[CartItemResponse]
    total_items: int
    subtotal_cents: int

    @computed_field
    @property
    def subtotal_display(self) -> str:
        """Return formatted cart subtotal."""
        return format_cents(self.subtotal_cents)


class OrderCreate(BaseModel):
    """Checkout payload used to convert the current cart into an order."""

    shipping_name: str = Field(min_length=2, max_length=120)
    shipping_address: str = Field(min_length=5, max_length=255)
    shipping_city: str = Field(min_length=2, max_length=100)
    shipping_postal_code: str = Field(min_length=2, max_length=30)
    shipping_country: str = Field(min_length=2, max_length=80)
    payment_method: Literal["card", "bank_transfer", "cash_on_delivery"] = "card"
    notes: str = Field(default="", max_length=1000)


class OrderStatusUpdate(BaseModel):
    """Admin payload to transition an order's fulfillment status."""

    status: OrderStatus


class OrderItemResponse(BaseModel):
    """Serialized order line item."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int | None
    product_name: str
    product_sku: str
    unit_price_cents: int
    quantity: int
    subtotal_cents: int

    @computed_field
    @property
    def unit_price_display(self) -> str:
        """Return formatted unit price."""
        return format_cents(self.unit_price_cents)

    @computed_field
    @property
    def subtotal_display(self) -> str:
        """Return formatted line subtotal."""
        return format_cents(self.subtotal_cents)


class OrderResponse(BaseModel):
    """Serialized order with line items and shipping summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    order_number: str
    user_id: int
    status: OrderStatus
    total_cents: int
    shipping_name: str
    shipping_address: str
    shipping_city: str
    shipping_postal_code: str
    shipping_country: str
    payment_method: str
    notes: str
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse]

    @computed_field
    @property
    def total_display(self) -> str:
        """Return formatted order total."""
        return format_cents(self.total_cents)


class OrderListResponse(BaseModel):
    """Paginated listing of orders."""

    items: list[OrderResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
