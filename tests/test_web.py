"""Fullstack web UI and health endpoint tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_endpoint(client: TestClient) -> None:
    """GET /health returns database connection status."""
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"


def test_storefront_homepage_and_static_assets(client: TestClient) -> None:
    """GET / renders SSR storefront HTML and static CSS/JS/SVG assets load cleanly."""
    home = client.get("/")
    assert home.status_code == 200
    assert "text/html" in home.headers["content-type"]
    assert "PyShop E-Commerce" in home.text
    assert "Keychron K2 Pro Mechanical Keyboard" in home.text

    css = client.get("/static/css/styles.css")
    js = client.get("/static/js/app.js")
    svg = client.get("/static/images/electronics.svg")
    assert css.status_code == 200
    assert js.status_code == 200
    assert svg.status_code == 200
