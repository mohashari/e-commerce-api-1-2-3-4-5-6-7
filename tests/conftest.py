"""Pytest fixtures providing isolated per-test SQLite databases and API clients."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

import app.database as db_module
from app.config import get_settings
from app.main import create_app
from app.seed import seed_initial_data


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    """Create a FastAPI TestClient backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_pyshop.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("SEED_DEMO_DATA", "true")
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-for-unit-tests-only-32-bytes")
    get_settings.cache_clear()

    test_engine = db_module.create_db_engine(f"sqlite:///{db_file}")
    test_session_local = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False
    )

    monkeypatch.setattr(db_module, "engine", test_engine)
    monkeypatch.setattr(db_module, "SessionLocal", test_session_local)

    import app.main as main_module

    monkeypatch.setattr(main_module, "SessionLocal", test_session_local)

    db_module.init_db(test_engine)
    with test_session_local() as session:
        seed_initial_data(session)

    application = create_app()

    def _override_get_db() -> Generator:
        session = test_session_local()
        try:
            yield session
        finally:
            session.close()

    application.dependency_overrides[db_module.get_db] = _override_get_db

    with TestClient(application) as test_client:
        yield test_client

    test_engine.dispose()
    get_settings.cache_clear()


@pytest.fixture()
def customer_headers(client: TestClient) -> dict[str, str]:
    """Authenticate as the seeded demo customer and return Bearer headers."""
    settings = get_settings()
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": settings.demo_customer_email,
            "password": settings.demo_customer_password,
        },
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(client: TestClient) -> dict[str, str]:
    """Authenticate as the seeded store administrator and return Bearer headers."""
    settings = get_settings()
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": settings.admin_email,
            "password": settings.admin_password,
        },
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
