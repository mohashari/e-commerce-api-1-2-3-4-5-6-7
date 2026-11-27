"""Shopping cart, checkout, stock reservation, and order lifecycle tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_cart_add_update_remove_and_clear(
    client: TestClient, customer_headers: dict[str, str]
) -> None:
    """Users can add, update, remove, and clear cart items with live total computation."""
    product = client.get("/api/v1/products?page_size=1").json()["items"][0]
    product_id = product["id"]

    add_resp = client.post(
        "/api/v1/cart/items",
        headers=customer_headers,
        json={"product_id": product_id, "quantity": 2},
    )
    assert add_resp.status_code == 201
    cart = add_resp.json()
    assert cart["total_items"] == 2
    assert cart["subtotal_cents"] == product["price_cents"] * 2

    upd_resp = client.patch(
        f"/api/v1/cart/items/{product_id}",
        headers=customer_headers,
        json={"quantity": 3},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["total_items"] == 3

    del_resp = client.delete(f"/api/v1/cart/items/{product_id}", headers=customer_headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["total_items"] == 0

    # Add again and clear entire cart
    client.post(
        "/api/v1/cart/items",
        headers=customer_headers,
        json={"product_id": product_id, "quantity": 1},
    )
    clear_resp = client.delete("/api/v1/cart", headers=customer_headers)
    assert clear_resp.status_code == 200
    assert clear_resp.json()["items"] == []


def test_cart_rejects_quantity_above_stock(
    client: TestClient, customer_headers: dict[str, str]
) -> None:
    """Adding more units than available in stock returns 400 Bad Request."""
    product = client.get("/api/v1/products?page_size=1").json()["items"][0]
    resp = client.post(
        "/api/v1/cart/items",
        headers=customer_headers,
        json={"product_id": product["id"], "quantity": product["stock_quantity"] + 1},
    )
    assert resp.status_code == 400


def test_checkout_deducts_stock_and_cancel_restores_stock(
    client: TestClient, customer_headers: dict[str, str]
) -> None:
    """Checkout creates an order, clears cart, deducts stock; cancelling restores stock."""
    product = client.get("/api/v1/products?page_size=1").json()["items"][0]
    product_id = product["id"]
    initial_stock = product["stock_quantity"]

    client.post(
        "/api/v1/cart/items",
        headers=customer_headers,
        json={"product_id": product_id, "quantity": 2},
    )

    checkout_resp = client.post(
        "/api/v1/orders",
        headers=customer_headers,
        json={
            "shipping_name": "Alex Mercer",
            "shipping_address": "742 Evergreen Terrace",
            "shipping_city": "Seattle",
            "shipping_postal_code": "98101",
            "shipping_country": "United States",
            "payment_method": "card",
            "notes": "Ring doorbell",
        },
    )
    assert checkout_resp.status_code == 201
    order = checkout_resp.json()
    assert order["status"] == "pending"
    assert order["total_cents"] == product["price_cents"] * 2
    assert len(order["items"]) == 1

    # Cart should now be empty
    assert client.get("/api/v1/cart", headers=customer_headers).json()["total_items"] == 0

    # Product stock should be reduced by 2
    updated_product = client.get(f"/api/v1/products/{product_id}").json()
    assert updated_product["stock_quantity"] == initial_stock - 2

    # Customer cancels pending order -> stock restored
    cancel_resp = client.post(f"/api/v1/orders/{order['id']}/cancel", headers=customer_headers)
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"

    restored_product = client.get(f"/api/v1/products/{product_id}").json()
    assert restored_product["stock_quantity"] == initial_stock


def test_admin_order_status_lifecycle_and_ownership_enforcement(
    client: TestClient,
    customer_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    """Admins can advance order status through valid states; other customers cannot read orders."""
    product = client.get("/api/v1/products?page_size=1").json()["items"][0]
    client.post(
        "/api/v1/cart/items",
        headers=customer_headers,
        json={"product_id": product["id"], "quantity": 1},
    )
    order_id = client.post(
        "/api/v1/orders",
        headers=customer_headers,
        json={
            "shipping_name": "Alex Mercer",
            "shipping_address": "100 Main St",
            "shipping_city": "Austin",
            "shipping_postal_code": "78701",
            "shipping_country": "United States",
        },
    ).json()["id"]

    # Another user should not access this order
    other_reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "other.user@example.com",
            "full_name": "Other User",
            "password": "Password123!",
        },
    ).json()
    other_headers = {"Authorization": f"Bearer {other_reg['access_token']}"}
    assert client.get(f"/api/v1/orders/{order_id}", headers=other_headers).status_code == 403

    # Admin transitions: pending -> paid -> shipped -> delivered
    for next_status in ("paid", "shipped", "delivered"):
        resp = client.patch(
            f"/api/v1/orders/{order_id}/status",
            headers=admin_headers,
            json={"status": next_status},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == next_status

    # Invalid transition from terminal delivered -> cancelled
    invalid = client.patch(
        f"/api/v1/orders/{order_id}/status",
        headers=admin_headers,
        json={"status": "cancelled"},
    )
    assert invalid.status_code == 400
