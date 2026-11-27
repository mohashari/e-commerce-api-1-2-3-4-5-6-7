"""Catalog (categories & products) endpoint tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_list_seeded_catalog(client: TestClient) -> None:
    """Public catalog endpoints return seeded categories and products."""
    cat_resp = client.get("/api/v1/categories")
    assert cat_resp.status_code == 200
    categories = cat_resp.json()
    assert len(categories) >= 4

    prod_resp = client.get("/api/v1/products")
    assert prod_resp.status_code == 200
    catalog = prod_resp.json()
    assert catalog["total"] >= 8
    assert len(catalog["items"]) >= 8


def test_filter_search_and_sort_products(client: TestClient) -> None:
    """Products can be searched by text, filtered by category slug, and sorted by price."""
    resp = client.get("/api/v1/products?category=electronics&sort=price_asc")
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) >= 2
    prices = [item["price_cents"] for item in items]
    assert prices == sorted(prices)

    search_resp = client.get("/api/v1/products?search=Keyboard")
    assert search_resp.status_code == 200
    assert any("Keyboard" in item["name"] for item in search_resp.json()["items"])


def test_get_product_by_id_and_slug(client: TestClient) -> None:
    """A product can be retrieved by either numeric ID or slug."""
    listing = client.get("/api/v1/products?page_size=1").json()["items"][0]
    by_id = client.get(f"/api/v1/products/{listing['id']}")
    by_slug = client.get(f"/api/v1/products/{listing['slug']}")
    assert by_id.status_code == 200
    assert by_slug.status_code == 200
    assert by_id.json()["sku"] == by_slug.json()["sku"]


def test_customer_cannot_mutate_catalog(
    client: TestClient, customer_headers: dict[str, str]
) -> None:
    """Non-admin customers receive 403 Forbidden when trying to create categories or products."""
    cat_resp = client.post(
        "/api/v1/categories",
        headers=customer_headers,
        json={"name": "Unauthorized Category"},
    )
    assert cat_resp.status_code == 403

    prod_resp = client.post(
        "/api/v1/products",
        headers=customer_headers,
        json={
            "name": "Unauthorized Product",
            "sku": "UNAUTH-001",
            "price_cents": 1000,
            "stock_quantity": 5,
            "category_id": 1,
        },
    )
    assert prod_resp.status_code == 403


def test_admin_category_and_product_crud(
    client: TestClient, admin_headers: dict[str, str]
) -> None:
    """Admins can create, update, and delete categories and products."""
    cat_resp = client.post(
        "/api/v1/categories",
        headers=admin_headers,
        json={"name": "Smart Home", "description": "Connected home devices"},
    )
    assert cat_resp.status_code == 201
    category_id = cat_resp.json()["id"]

    prod_resp = client.post(
        "/api/v1/products",
        headers=admin_headers,
        json={
            "name": "Matter Smart Plug",
            "sku": "SMRT-PLG-101",
            "description": "Energy monitoring smart outlet.",
            "price_cents": 2499,
            "stock_quantity": 12,
            "category_id": category_id,
        },
    )
    assert prod_resp.status_code == 201
    product_id = prod_resp.json()["id"]
    assert prod_resp.json()["price_display"] == "$24.99"

    # Cannot delete category while it still owns a product
    conflict_del = client.delete(f"/api/v1/categories/{category_id}", headers=admin_headers)
    assert conflict_del.status_code == 409

    # Update product stock and price
    patch_resp = client.patch(
        f"/api/v1/products/{product_id}",
        headers=admin_headers,
        json={"price_cents": 1999, "stock_quantity": 20},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["stock_quantity"] == 20
    assert patch_resp.json()["price_display"] == "$19.99"

    # Delete product, then delete empty category
    assert client.delete(f"/api/v1/products/{product_id}", headers=admin_headers).status_code == 204
    assert client.delete(f"/api/v1/categories/{category_id}", headers=admin_headers).status_code == 204
