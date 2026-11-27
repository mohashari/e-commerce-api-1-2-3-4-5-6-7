# PyShop E-Commerce API & Fullstack Storefront

A clean, modular, fullstack Python e-commerce application built with **FastAPI**, **SQLAlchemy 2.0**, **Pydantic v2**, **PyJWT**, **bcrypt**, and **Jinja2**. It delivers both a production-structured RESTful JSON API (`/api/v1/*`) and an interactive server-rendered storefront UI (`/`).

---

## Documentation Overview (Diataxis Framework)

This documentation follows the [Diataxis](https://diataxis.fr/) framework:

1. **[Tutorial](#1-tutorial-getting-started-step-by-step)** — Learning-oriented walkthrough from zero to a completed checkout.
2. **[How-To Guide](#2-how-to-guide)** — Task-oriented recipes for running, configuring, administering, and testing.
3. **[Reference](#3-reference)** — Exact API endpoints, query parameters, environment variables, and dependencies.
4. **[Explanation](#4-explanation)** — Architecture, database design, order state machine, and engineering trade-offs.

---

## 1. Tutorial: Getting Started Step-by-Step

In this tutorial, you will install PyShop, start the fullstack server, sign in as a customer, add a product to your cart, and place your first order.

### Prerequisites

- Python **3.11+** installed (`python3 --version`)
- `pip` and `venv` available

### Step 1: Create a Virtual Environment and Install Dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

*(Alternatively, install the package in editable mode with `pip install -e ".[dev]"` to enable the `pyshop` CLI command.)*

### Step 2: Configure Environment Variables

Copy the example configuration file:

```bash
cp .env.example .env
```

The default `.env.example` uses a local SQLite database (`sqlite:///./pyshop.db`) and seeds demo accounts and sample catalog items automatically on startup.

### Step 3: Start the Application

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Or, if installed via `pip install -e .`:

```bash
pyshop
```

### Step 4: Browse the Storefront and Complete a Purchase

1. Open **`http://localhost:8000`** in your browser.
2. Click **Sign In** in the top navigation bar, then click **Fill Customer** (`customer@pyshop.dev` / `CustomerPassword123!`) and submit.
3. Click **Add to Cart** on any product card (for example, *Keychron K2 Pro Mechanical Keyboard*).
4. Click **Cart** in the top-right corner, review your items, and click **Proceed to Checkout**.
5. Fill in the shipping address, select a payment method, and click **Place Order**.
6. You are automatically redirected to **My Orders**, where you can inspect your order confirmation (`ORD-YYYYMMDD-XXXXXX`) or cancel a `pending` order.

### Step 5: Explore the Interactive API Docs

Visit **`http://localhost:8000/docs`** for Swagger UI or **`http://localhost:8000/redoc`** for ReDoc to test every API endpoint directly.

---

## 2. How-To Guide

### How to Run the Automated Test Suite

Tests run against isolated temporary SQLite databases created per test function—your local `pyshop.db` is never modified.

```bash
pytest
```

With coverage reporting:

```bash
pytest --cov=app --cov-report=term-missing
```

### How to Use the REST API via `curl`

#### 1. Register or Log In to Obtain a Bearer Token

```bash
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "customer@pyshop.dev", "password": "CustomerPassword123!"}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")
```

#### 2. Search and Filter the Product Catalog

```bash
curl "http://localhost:8000/api/v1/products?category=electronics&sort=price_asc&in_stock_only=true"
```

#### 3. Add an Item to Your Cart and Check Out

```bash
curl -X POST http://localhost:8000/api/v1/cart/items \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"product_id": 1, "quantity": 2}'

curl -X POST http://localhost:8000/api/v1/orders \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "shipping_name": "Alex Mercer",
    "shipping_address": "742 Evergreen Terrace",
    "shipping_city": "Seattle",
    "shipping_postal_code": "98101",
    "shipping_country": "United States",
    "payment_method": "card"
  }'
```

### How to Manage Products and Orders as an Administrator

1. Sign in via the Web UI using **Fill Admin** (`admin@pyshop.dev` / `AdminPassword123!`) and open the **Admin** tab, **or** authenticate via `POST /api/v1/auth/login` with the admin credentials.
2. Create categories (`POST /api/v1/categories`), add products (`POST /api/v1/products`), or adjust inventory (`PATCH /api/v1/products/{product_id}`).
3. Advance customer orders (`PATCH /api/v1/orders/{order_id}/status`) through `paid` $\rightarrow$ `shipped` $\rightarrow$ `delivered`, or `cancelled`.

### How to Switch from SQLite to PostgreSQL

1. Install a PostgreSQL driver such as `psycopg[binary]`.
2. Update `DATABASE_URL` in `.env`:
   ```env
   DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/pyshop
   ```
3. Restart the application; SQLAlchemy creates all tables automatically on startup.

### How to Disable Demo Seeding for Production

Set `SEED_DEMO_DATA=false` and provide a cryptographically strong `SECRET_KEY` in `.env`:

```env
APP_ENV=production
SEED_DEMO_DATA=false
SECRET_KEY=<generate-with-openssl-rand-hex-32>
```

---

## 3. Reference

### Project Layout

```text
.
├── app/
│   ├── __init__.py
│   ├── config.py              # Environment-backed Settings dataclass
│   ├── database.py            # SQLAlchemy 2.0 engine, SessionLocal, Base, init_db
│   ├── exceptions.py          # Domain exception hierarchy mapped to HTTP codes
│   ├── main.py                # FastAPI factory, lifespan hook, Uvicorn runner
│   ├── models.py              # ORM models: User, Category, Product, CartItem, Order, OrderItem
│   ├── schemas.py             # Pydantic v2 request/response schemas
│   ├── security.py            # bcrypt hashing, PyJWT tokens, auth dependencies
│   ├── seed.py                # Idempotent initial demo data seeder
│   ├── utils.py               # Shared UTC timestamps, slugify, and currency formatting
│   ├── routers/
│   │   ├── auth.py            # /api/v1/auth/*
│   │   ├── cart.py            # /api/v1/cart/*
│   │   ├── categories.py      # /api/v1/categories/*
│   │   ├── orders.py          # /api/v1/orders/*
│   │   ├── products.py        # /api/v1/products/*
│   │   └── web.py             # / (SSR storefront) and /health
│   ├── services/
│   │   ├── auth_service.py    # Registration and login business logic
│   │   ├── cart_service.py    # Cart calculations and stock checks
│   │   ├── catalog_service.py # Category & product CRUD, filtering, pagination
│   │   └── order_service.py   # Atomic checkout, state transitions, stock restoration
│   ├── static/
│   │   ├── css/styles.css     # Storefront & admin dashboard styles
│   │   ├── images/*.svg       # Local vector product illustrations
│   │   └── js/app.js          # Interactive storefront SPA client
│   └── templates/
│       ├── base.html          # Base Jinja2 layout
│       └── index.html         # Storefront, cart drawer, modals, admin panel
├── tests/
│   ├── conftest.py            # Isolated per-test database and client fixtures
│   ├── test_auth.py
│   ├── test_cart_and_orders.py
│   ├── test_catalog.py
│   └── test_web.py
├── .env.example
├── LICENSE                    # MIT License
├── pyproject.toml
└── requirements.txt
```

### API Endpoints

#### System & Web UI

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Public | Server-rendered fullstack storefront UI |
| `GET` | `/health` | Public | API and database health probe |
| `GET` | `/docs` | Public | OpenAPI Swagger interactive documentation |
| `GET` | `/redoc` | Public | ReDoc API documentation |

#### Authentication (`/api/v1/auth`)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Public | Register a new customer account (`201`) |
| `POST` | `/api/v1/auth/login` | Public | Authenticate and receive a Bearer JWT |
| `GET` | `/api/v1/auth/me` | Bearer | Fetch current authenticated user profile |

#### Categories (`/api/v1/categories`)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/categories` | Public | List all categories alphabetically |
| `GET` | `/api/v1/categories/{category_id}` | Public | Get a single category by ID |
| `POST` | `/api/v1/categories` | Admin | Create a new category (`201`) |
| `PATCH` | `/api/v1/categories/{category_id}` | Admin | Update category fields |
| `DELETE` | `/api/v1/categories/{category_id}` | Admin | Delete an empty category (`204`) |

#### Products (`/api/v1/products`)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/products` | Public | List/search/filter/paginate products |
| `GET` | `/api/v1/products/{identifier}` | Public | Fetch product by numeric ID or slug |
| `POST` | `/api/v1/products` | Admin | Create a new product (`201`) |
| `PATCH` | `/api/v1/products/{product_id}` | Admin | Update product attributes or stock |
| `DELETE` | `/api/v1/products/{product_id}` | Admin | Delete a product (`204`) |

**Query parameters for `GET /api/v1/products`:**
- `search` (`str`): Case-insensitive match against product name, description, or SKU.
- `category` (`str`): Filter by category slug (e.g., `electronics`).
- `category_id` (`int`): Filter by category primary key.
- `min_price_cents` / `max_price_cents` (`int`): Inclusive price bounds in integer cents.
- `in_stock_only` (`bool`): Restrict results to `stock_quantity > 0`.
- `include_inactive` (`bool`): Include inactive products (honored for admin tokens only).
- `sort` (`newest | price_asc | price_desc | name_asc`): Result ordering.
- `page` (`int >= 1`), `page_size` (`1..100`): Pagination controls.

#### Shopping Cart (`/api/v1/cart`)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/cart` | Bearer | Get current cart items and computed totals |
| `POST` | `/api/v1/cart/items` | Bearer | Add product or increment quantity (`201`) |
| `PATCH` | `/api/v1/cart/items/{product_id}` | Bearer | Set exact quantity for a cart item |
| `DELETE` | `/api/v1/cart/items/{product_id}` | Bearer | Remove a single product from cart |
| `DELETE` | `/api/v1/cart` | Bearer | Clear all items from cart |

#### Orders (`/api/v1/orders`)

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/orders` | Bearer | Checkout current cart into an order (`201`) |
| `GET` | `/api/v1/orders` | Bearer | List authenticated customer's orders |
| `GET` | `/api/v1/orders/all` | Admin | List all orders across all customers |
| `GET` | `/api/v1/orders/{order_id}` | Owner / Admin | Get order details and line items |
| `POST` | `/api/v1/orders/{order_id}/cancel` | Owner / Admin | Cancel order and restore inventory |
| `PATCH` | `/api/v1/orders/{order_id}/status` | Admin | Transition fulfillment status |

### Environment Variables

| Variable | Default | Description |
| :--- | :--- | :--- |
| `APP_NAME` | `PyShop E-Commerce` | Application display name and OpenAPI title |
| `APP_ENV` | `development` | Runtime environment label |
| `DEBUG` | `false` | Enables Uvicorn auto-reload when `true` |
| `HOST` | `0.0.0.0` | Bind address for `pyshop` CLI runner |
| `PORT` | `8000` | Bind port for `pyshop` CLI runner |
| `DATABASE_URL` | `sqlite:///./pyshop.db` | SQLAlchemy connection string |
| `SECRET_KEY` | *(dev fallback)* | HMAC signing secret for JWT access tokens |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Access token lifetime in minutes |
| `SEED_DEMO_DATA` | `true` | Seeds demo accounts & products if DB is empty |
| `ADMIN_EMAIL` | `admin@pyshop.dev` | Initial seeded administrator email |
| `ADMIN_PASSWORD` | `AdminPassword123!` | Initial seeded administrator password |
| `DEMO_CUSTOMER_EMAIL` | `customer@pyshop.dev` | Initial seeded customer email |
| `DEMO_CUSTOMER_PASSWORD` | `CustomerPassword123!` | Initial seeded customer password |

### Core Dependencies

- **FastAPI** (`>=0.115.0`) — Async-ready web framework & OpenAPI schema generation
- **Uvicorn** (`>=0.30.0`) — ASGI server
- **SQLAlchemy** (`>=2.0.30`) — Typed ORM (`Mapped` / `mapped_column`) and unit-of-work transactions
- **Pydantic** (`>=2.7.0`) & **email-validator** — Strict input validation and serialization
- **PyJWT** (`>=2.8.0`) & **bcrypt** (`>=4.1.0`) — Stateless JWT authentication and salted password hashing
- **Jinja2** (`>=3.1.4`) — Server-side HTML rendering for the storefront
- **python-dotenv** (`>=1.0.1`) — `.env` environment loading

---

## 4. Explanation

### System Architecture

PyShop uses a **layered architecture** that decouples HTTP transport concerns from domain logic and persistence:

```mermaid
flowchart LR
    Browser["Storefront UI (HTML/CSS/JS)"] -->|"SSR GET / & REST JSON"| FastAPI["FastAPI App & Routers"]
    APIClient["External API Client / Swagger"] -->|"Bearer JWT + JSON"| FastAPI
    FastAPI -->|"Depends(get_current_user / admin)"| Security["Security Layer (PyJWT + bcrypt)"]
    FastAPI -->|"DTO Validation (Pydantic v2)"| Services["Service Layer (Auth, Catalog, Cart, Order)"]
    Services -->|"Domain Errors"| Exceptions["AppError Handler -> JSON HTTP Status"]
    Services -->|"SQLAlchemy 2.0 ORM"| Database[("SQLite / PostgreSQL")]
```

1. **Routers (`app/routers/`)** handle HTTP verbs, query/path parameter parsing, dependency injection, and status codes. They contain no SQL queries.
2. **Services (`app/services/`)** implement all business rules (stock validation, slug/SKU uniqueness, atomic checkout, state transitions) and raise typed `AppError` exceptions (`app/exceptions.py`), which a single FastAPI exception handler translates into clean JSON responses.
3. **Models (`app/models.py`)** use SQLAlchemy 2.0 declarative mappings with explicit database constraints (`CheckConstraint`, `UniqueConstraint`, foreign keys with `ON DELETE` rules).

### Database Schema (ER Diagram)

```mermaid
erDiagram
    USERS ||--o{ CART_ITEMS : "owns"
    USERS ||--o{ ORDERS : "places"
    CATEGORIES ||--o{ PRODUCTS : "contains"
    PRODUCTS ||--o{ CART_ITEMS : "referenced in"
    PRODUCTS ||--o{ ORDER_ITEMS : "snapshotted into"
    ORDERS ||--|{ ORDER_ITEMS : "composed of"

    USERS {
        int id PK
        string email UK
        string full_name
        string hashed_password
        bool is_active
        bool is_admin
        datetime created_at
    }
    CATEGORIES {
        int id PK
        string name UK
        string slug UK
        text description
        datetime created_at
    }
    PRODUCTS {
        int id PK
        string name
        string slug UK
        string sku UK
        int price_cents
        int stock_quantity
        bool is_active
        int category_id FK
    }
    CART_ITEMS {
        int id PK
        int user_id FK
        int product_id FK
        int quantity
    }
    ORDERS {
        int id PK
        string order_number UK
        int user_id FK
        enum status
        int total_cents
        string shipping_name
        string shipping_address
        string payment_method
    }
    ORDER_ITEMS {
        int id PK
        int order_id FK
        int product_id FK
        string product_name
        string product_sku
        int unit_price_cents
        int quantity
        int subtotal_cents
    }
```

### Order Lifecycle & Inventory Consistency

Monetary values are stored strictly as **integer cents** (`price_cents`, `total_cents`, `unit_price_cents`, `subtotal_cents`) to eliminate binary floating-point rounding drift.

During checkout (`order_service.checkout_cart`), all cart lines are validated against active status and `stock_quantity`, stock is decremented, immutable product snapshots (`product_name`, `product_sku`, `unit_price_cents`) are written to `order_items`, and the cart is cleared inside a single database transaction.

Order status changes follow an explicit finite state machine:

```mermaid
stateDiagram-v2
    [*] --> pending : Checkout Cart
    pending --> paid : Admin Marks Paid
    pending --> cancelled : Customer or Admin Cancels (Restores Stock)
    paid --> shipped : Admin Ships Order
    paid --> cancelled : Admin Cancels (Restores Stock)
    shipped --> delivered : Admin Marks Delivered
    delivered --> [*]
    cancelled --> [*]
```

When an order transitions to `cancelled` from `pending` or `paid`, `_restore_order_inventory` automatically adds each line item's `quantity` back to `Product.stock_quantity`. Terminal states (`delivered`, `cancelled`) reject any further transitions with `400 Bad Request`.

---

## License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.
