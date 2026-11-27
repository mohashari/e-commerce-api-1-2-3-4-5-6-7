/* PyShop Fullstack Storefront Client */

const STORAGE_TOKEN_KEY = "pyshop_access_token";

const state = {
    token: localStorage.getItem(STORAGE_TOKEN_KEY) || null,
    user: null,
    cart: { items: [], total_items: 0, subtotal_cents: 0, subtotal_display: "$0.00" },
    filters: {
        search: "",
        category: "",
        sort: "newest",
        inStockOnly: false,
        page: 1,
    },
    authMode: "login",
};

function escapeHtml(value) {
    const div = document.createElement("div");
    div.textContent = value ?? "";
    return div.innerHTML;
}

function showToast(message, type = "info") {
    const container = document.getElementById("toast-container");
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => toast.remove(), 3400);
}

async function apiRequest(path, options = {}) {
    const headers = new Headers(options.headers || {});
    if (options.body && !(options.body instanceof FormData)) {
        headers.set("Content-Type", "application/json");
    }
    if (state.token) {
        headers.set("Authorization", `Bearer ${state.token}`);
    }

    const response = await fetch(path, { ...options, headers });
    if (response.status === 204) {
        return null;
    }

    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        const message = Array.isArray(data.detail)
            ? data.detail.map((item) => item.msg).join(", ")
            : data.detail || "Request failed";
        throw new Error(message);
    }
    return data;
}

function setToken(token) {
    state.token = token;
    if (token) {
        localStorage.setItem(STORAGE_TOKEN_KEY, token);
    } else {
        localStorage.removeItem(STORAGE_TOKEN_KEY);
    }
}

function openModal(id) {
    document.getElementById(id).classList.remove("hidden");
}

function closeModal(id) {
    document.getElementById(id).classList.add("hidden");
}

function switchView(viewName) {
    document.querySelectorAll(".view-section").forEach((el) => el.classList.add("hidden"));
    document.getElementById(`view-${viewName}`).classList.remove("hidden");

    document.querySelectorAll(".nav-btn").forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.view === viewName);
    });

    if (viewName === "orders") {
        loadMyOrders();
    } else if (viewName === "admin") {
        loadAdminDashboard();
    }
}

function updateAuthUI() {
    const guestBox = document.getElementById("auth-guest-actions");
    const userBox = document.getElementById("auth-user-actions");
    const ordersNav = document.getElementById("nav-orders");
    const adminNav = document.getElementById("nav-admin");
    const userLabel = document.getElementById("user-display-name");

    if (state.user) {
        guestBox.classList.add("hidden");
        userBox.classList.remove("hidden");
        ordersNav.classList.remove("hidden");
        adminNav.classList.toggle("hidden", !state.user.is_admin);
        userLabel.textContent = `${state.user.full_name}${state.user.is_admin ? " (Admin)" : ""}`;
    } else {
        guestBox.classList.remove("hidden");
        userBox.classList.add("hidden");
        ordersNav.classList.add("hidden");
        adminNav.classList.add("hidden");
        userLabel.textContent = "";
    }
}

async function restoreSession() {
    if (!state.token) {
        updateAuthUI();
        return;
    }
    try {
        state.user = await apiRequest("/api/v1/auth/me");
        updateAuthUI();
        await loadCart();
    } catch {
        setToken(null);
        state.user = null;
        updateAuthUI();
    }
}

function setAuthMode(mode) {
    state.authMode = mode;
    const isRegister = mode === "register";
    document.getElementById("auth-modal-title").textContent = isRegister ? "Create Account" : "Sign In";
    document.getElementById("auth-submit-btn").textContent = isRegister ? "Register" : "Sign In";
    document.getElementById("auth-name-group").classList.toggle("hidden", !isRegister);
    document.getElementById("auth-full-name").required = isRegister;
    document.getElementById("auth-switch-prompt").textContent = isRegister
        ? "Already have an account?"
        : "Need an account?";
    document.getElementById("btn-toggle-auth-mode").textContent = isRegister ? "Sign in" : "Create one";
}

async function loadProducts() {
    const params = new URLSearchParams({
        page: String(state.filters.page),
        page_size: "12",
        sort: state.filters.sort,
    });
    if (state.filters.search.trim()) {
        params.set("search", state.filters.search.trim());
    }
    if (state.filters.category) {
        params.set("category", state.filters.category);
    }
    if (state.filters.inStockOnly) {
        params.set("in_stock_only", "true");
    }

    const data = await apiRequest(`/api/v1/products?${params.toString()}`);
    renderProductGrid(data);
}

function renderProductGrid(data) {
    const grid = document.getElementById("product-grid");
    const countEl = document.getElementById("hero-product-count");
    if (countEl) {
        countEl.textContent = String(data.total);
    }

    if (!data.items.length) {
        grid.innerHTML = `<div class="panel"><p class="muted">No products match your current filters.</p></div>`;
        document.getElementById("catalog-pagination").innerHTML = "";
        return;
    }

    grid.innerHTML = data.items
        .map((product) => {
            const stockBadge =
                product.stock_quantity === 0
                    ? `<span class="stock-pill out">Out of Stock</span>`
                    : product.stock_quantity <= 5
                    ? `<span class="stock-pill low">Only ${product.stock_quantity} left</span>`
                    : "";
            const categoryName = product.category ? product.category.name : "Catalog";
            const img = product.image_url || "/static/images/product-fallback.svg";
            return `
            <article class="product-card" data-product-id="${product.id}">
                <div class="product-image-wrap">
                    <img src="${escapeHtml(img)}" alt="${escapeHtml(product.name)}" loading="lazy">
                    ${stockBadge}
                </div>
                <div class="product-body">
                    <span class="product-category">${escapeHtml(categoryName)}</span>
                    <h3 class="product-title">${escapeHtml(product.name)}</h3>
                    <p class="product-desc">${escapeHtml(product.description)}</p>
                    <div class="product-footer">
                        <span class="product-price">${escapeHtml(product.price_display)}</span>
                        <div class="product-actions">
                            <button type="button" class="btn btn-outline btn-sm btn-view-product" data-id="${product.id}">Details</button>
                            <button type="button" class="btn btn-primary btn-sm btn-add-cart" data-id="${product.id}" ${
                product.stock_quantity === 0 ? "disabled" : ""
            }>Add to Cart</button>
                        </div>
                    </div>
                </div>
            </article>`;
        })
        .join("");

    const pagination = document.getElementById("catalog-pagination");
    if (data.total_pages <= 1) {
        pagination.innerHTML = "";
        return;
    }
    let pagesHtml = "";
    for (let p = 1; p <= data.total_pages; p += 1) {
        pagesHtml += `<button type="button" class="btn btn-sm ${
            p === data.page ? "btn-primary" : "btn-outline"
        } btn-page" data-page="${p}">${p}</button>`;
    }
    pagination.innerHTML = pagesHtml;
}

async function openProductDetails(productId) {
    try {
        const product = await apiRequest(`/api/v1/products/${productId}`);
        const img = product.image_url || "/static/images/product-fallback.svg";
        document.getElementById("product-modal-title").textContent = product.name;
        document.getElementById("product-modal-body").innerHTML = `
            <img src="${escapeHtml(img)}" alt="${escapeHtml(product.name)}">
            <div>
                <p class="product-category">${escapeHtml(product.category?.name || "Catalog")}</p>
                <h3>${escapeHtml(product.price_display)}</h3>
                <p>${escapeHtml(product.description)}</p>
                <p class="muted">SKU: ${escapeHtml(product.sku)} &bull; In stock: ${product.stock_quantity}</p>
                <div class="product-actions">
                    <button type="button" class="btn btn-primary btn-add-cart" data-id="${product.id}" ${
            product.stock_quantity === 0 ? "disabled" : ""
        }>Add to Cart</button>
                </div>
            </div>
        `;
        openModal("product-modal");
    } catch (err) {
        showToast(err.message, "error");
    }
}

async function loadCart() {
    if (!state.token) {
        state.cart = { items: [], total_items: 0, subtotal_cents: 0, subtotal_display: "$0.00" };
        renderCart();
        return;
    }
    state.cart = await apiRequest("/api/v1/cart");
    renderCart();
}

function renderCart() {
    document.getElementById("cart-count-badge").textContent = String(state.cart.total_items || 0);
    document.getElementById("cart-subtotal-display").textContent = state.cart.subtotal_display || "$0.00";
    const container = document.getElementById("cart-items-container");

    if (!state.user) {
        container.innerHTML = `<p class="muted">Sign in to save items to your shopping cart.</p>`;
        return;
    }

    if (!state.cart.items.length) {
        container.innerHTML = `<p class="muted">Your shopping cart is empty.</p>`;
        return;
    }

    container.innerHTML = state.cart.items
        .map(
            (item) => `
        <div class="cart-item">
            <div>
                <strong>${escapeHtml(item.product_name)}</strong>
                <div class="muted">${escapeHtml(item.unit_price_display)} &times; ${item.quantity} = <strong>${escapeHtml(
                item.subtotal_display
            )}</strong></div>
            </div>
            <div class="cart-item-qty">
                <button type="button" class="btn btn-outline btn-sm btn-qty-dec" data-id="${item.product_id}" data-qty="${
                item.quantity - 1
            }">-</button>
                <span>${item.quantity}</span>
                <button type="button" class="btn btn-outline btn-sm btn-qty-inc" data-id="${item.product_id}" data-qty="${
                item.quantity + 1
            }">+</button>
                <button type="button" class="btn btn-outline btn-sm btn-remove-item" data-id="${
                    item.product_id
                }">&times;</button>
            </div>
        </div>`
        )
        .join("");
}

async function addToCart(productId) {
    if (!state.user) {
        setAuthMode("login");
        openModal("auth-modal");
        showToast("Please sign in to add items to your cart.");
        return;
    }
    try {
        state.cart = await apiRequest("/api/v1/cart/items", {
            method: "POST",
            body: JSON.stringify({ product_id: Number(productId), quantity: 1 }),
        });
        renderCart();
        showToast("Added to cart", "success");
    } catch (err) {
        showToast(err.message, "error");
    }
}

async function loadMyOrders() {
    const container = document.getElementById("orders-list");
    try {
        const data = await apiRequest("/api/v1/orders");
        if (!data.items.length) {
            container.innerHTML = `<div class="panel"><p class="muted">You have not placed any orders yet.</p></div>`;
            return;
        }
        container.innerHTML = data.items
            .map((order) => {
                const itemsHtml = order.items
                    .map(
                        (item) =>
                            `<li>${escapeHtml(item.product_name)} &times; ${item.quantity} &mdash; ${escapeHtml(
                                item.subtotal_display
                            )}</li>`
                    )
                    .join("");
                const cancelBtn =
                    order.status === "pending"
                        ? `<button type="button" class="btn btn-outline btn-sm btn-cancel-order" data-id="${order.id}">Cancel Order</button>`
                        : "";
                return `
                <article class="order-card">
                    <div class="order-card-header">
                        <div>
                            <strong>${escapeHtml(order.order_number)}</strong>
                            <span class="muted"> &bull; ${new Date(order.created_at).toLocaleString()}</span>
                        </div>
                        <div class="product-actions">
                            <span class="status-badge status-${escapeHtml(order.status)}">${escapeHtml(
                    order.status
                )}</span>
                            <strong>${escapeHtml(order.total_display)}</strong>
                            ${cancelBtn}
                        </div>
                    </div>
                    <p class="muted">Ship to: ${escapeHtml(order.shipping_name)}, ${escapeHtml(
                    order.shipping_address
                )}, ${escapeHtml(order.shipping_city)} ${escapeHtml(order.shipping_postal_code)}</p>
                    <ul>${itemsHtml}</ul>
                </article>`;
            })
            .join("");
    } catch (err) {
        showToast(err.message, "error");
    }
}

async function loadAdminDashboard() {
    try {
        const [categories, productsData, ordersData] = await Promise.all([
            apiRequest("/api/v1/categories"),
            apiRequest("/api/v1/products?include_inactive=true&page_size=50"),
            apiRequest("/api/v1/orders/all?page_size=50"),
        ]);

        const catSelect = document.getElementById("admin-product-category");
        catSelect.innerHTML = categories
            .map((cat) => `<option value="${cat.id}">${escapeHtml(cat.name)}</option>`)
            .join("");

        document.getElementById("admin-products-table").innerHTML = `
            <table>
                <thead>
                    <tr><th>SKU</th><th>Name</th><th>Category</th><th>Price</th><th>Stock</th><th>Actions</th></tr>
                </thead>
                <tbody>
                    ${productsData.items
                        .map(
                            (p) => `
                        <tr>
                            <td>${escapeHtml(p.sku)}</td>
                            <td>${escapeHtml(p.name)}</td>
                            <td>${escapeHtml(p.category?.name || "")}</td>
                            <td>${escapeHtml(p.price_display)}</td>
                            <td>${p.stock_quantity}</td>
                            <td>
                                <button type="button" class="btn btn-outline btn-sm btn-admin-restock" data-id="${
                                    p.id
                                }" data-stock="${p.stock_quantity + 5}">+5 Stock</button>
                                <button type="button" class="btn btn-danger btn-sm btn-admin-delete-product" data-id="${
                                    p.id
                                }">Delete</button>
                            </td>
                        </tr>`
                        )
                        .join("")}
                </tbody>
            </table>`;

        const statuses = ["pending", "paid", "shipped", "delivered", "cancelled"];
        document.getElementById("admin-orders-table").innerHTML = ordersData.items.length
            ? `
            <table>
                <thead>
                    <tr><th>Order #</th><th>Recipient</th><th>Total</th><th>Status</th><th>Update Status</th></tr>
                </thead>
                <tbody>
                    ${ordersData.items
                        .map(
                            (order) => `
                        <tr>
                            <td>${escapeHtml(order.order_number)}</td>
                            <td>${escapeHtml(order.shipping_name)}</td>
                            <td>${escapeHtml(order.total_display)}</td>
                            <td><span class="status-badge status-${escapeHtml(order.status)}">${escapeHtml(
                                order.status
                            )}</span></td>
                            <td>
                                <select class="admin-order-status-select" data-id="${order.id}">
                                    ${statuses
                                        .map(
                                            (s) =>
                                                `<option value="${s}" ${s === order.status ? "selected" : ""}>${s}</option>`
                                        )
                                        .join("")}
                                </select>
                            </td>
                        </tr>`
                        )
                        .join("")}
                </tbody>
            </table>`
            : `<p class="muted">No orders have been placed yet.</p>`;
    } catch (err) {
        showToast(err.message, "error");
    }
}

document.addEventListener("DOMContentLoaded", () => {
    restoreSession();

    // Navigation
    document.querySelectorAll(".nav-btn").forEach((btn) => {
        btn.addEventListener("click", () => switchView(btn.dataset.view));
    });
    document.getElementById("brand-home").addEventListener("click", (e) => {
        e.preventDefault();
        switchView("catalog");
    });

    // Catalog filters
    let searchTimer = null;
    document.getElementById("search-input").addEventListener("input", (e) => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => {
            state.filters.search = e.target.value;
            state.filters.page = 1;
            loadProducts();
        }, 250);
    });
    document.getElementById("sort-select").addEventListener("change", (e) => {
        state.filters.sort = e.target.value;
        state.filters.page = 1;
        loadProducts();
    });
    document.getElementById("in-stock-checkbox").addEventListener("change", (e) => {
        state.filters.inStockOnly = e.target.checked;
        state.filters.page = 1;
        loadProducts();
    });
    document.getElementById("category-chips").addEventListener("click", (e) => {
        const chip = e.target.closest(".chip");
        if (!chip) return;
        document.querySelectorAll("#category-chips .chip").forEach((c) => c.classList.remove("active"));
        chip.classList.add("active");
        state.filters.category = chip.dataset.category || "";
        state.filters.page = 1;
        loadProducts();
    });
    document.getElementById("catalog-pagination").addEventListener("click", (e) => {
        const btn = e.target.closest(".btn-page");
        if (!btn) return;
        state.filters.page = Number(btn.dataset.page);
        loadProducts();
    });

    // Delegated Product & Modal Actions
    document.body.addEventListener("click", async (e) => {
        const closeTarget = e.target.closest("[data-close-modal]");
        if (closeTarget) {
            closeModal(closeTarget.dataset.closeModal);
            return;
        }
        const addBtn = e.target.closest(".btn-add-cart");
        if (addBtn) {
            await addToCart(addBtn.dataset.id);
            return;
        }
        const detailBtn = e.target.closest(".btn-view-product");
        if (detailBtn) {
            await openProductDetails(detailBtn.dataset.id);
            return;
        }
        const cancelOrderBtn = e.target.closest(".btn-cancel-order");
        if (cancelOrderBtn) {
            try {
                await apiRequest(`/api/v1/orders/${cancelOrderBtn.dataset.id}/cancel`, { method: "POST" });
                showToast("Order cancelled and stock restored", "success");
                loadMyOrders();
                loadProducts();
            } catch (err) {
                showToast(err.message, "error");
            }
        }
    });

    // Cart Drawer
    const cartDrawer = document.getElementById("cart-drawer");
    document.getElementById("btn-open-cart").addEventListener("click", async () => {
        cartDrawer.classList.remove("hidden");
        await loadCart();
    });
    document.getElementById("btn-close-cart").addEventListener("click", () => cartDrawer.classList.add("hidden"));
    document.getElementById("cart-backdrop").addEventListener("click", () => cartDrawer.classList.add("hidden"));

    document.getElementById("cart-items-container").addEventListener("click", async (e) => {
        const decBtn = e.target.closest(".btn-qty-dec");
        const incBtn = e.target.closest(".btn-qty-inc");
        const removeBtn = e.target.closest(".btn-remove-item");
        try {
            if (removeBtn || (decBtn && Number(decBtn.dataset.qty) <= 0)) {
                const productId = (removeBtn || decBtn).dataset.id;
                state.cart = await apiRequest(`/api/v1/cart/items/${productId}`, { method: "DELETE" });
                renderCart();
            } else if (decBtn || incBtn) {
                const btn = decBtn || incBtn;
                state.cart = await apiRequest(`/api/v1/cart/items/${btn.dataset.id}`, {
                    method: "PATCH",
                    body: JSON.stringify({ quantity: Number(btn.dataset.qty) }),
                });
                renderCart();
            }
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("btn-clear-cart").addEventListener("click", async () => {
        if (!state.user) return;
        state.cart = await apiRequest("/api/v1/cart", { method: "DELETE" });
        renderCart();
    });

    document.getElementById("btn-open-checkout").addEventListener("click", () => {
        if (!state.user) {
            setAuthMode("login");
            openModal("auth-modal");
            return;
        }
        if (!state.cart.items.length) {
            showToast("Add items to your cart before checking out.", "error");
            return;
        }
        cartDrawer.classList.add("hidden");
        openModal("checkout-modal");
    });

    // Auth Modal & Form
    document.getElementById("btn-open-login").addEventListener("click", () => {
        setAuthMode("login");
        openModal("auth-modal");
    });
    document.getElementById("btn-open-register").addEventListener("click", () => {
        setAuthMode("register");
        openModal("auth-modal");
    });
    document.getElementById("btn-toggle-auth-mode").addEventListener("click", () => {
        setAuthMode(state.authMode === "login" ? "register" : "login");
    });
    document.getElementById("btn-demo-customer").addEventListener("click", (e) => {
        setAuthMode("login");
        document.getElementById("auth-email").value = e.target.dataset.email;
        document.getElementById("auth-password").value = e.target.dataset.password;
    });
    document.getElementById("btn-demo-admin").addEventListener("click", (e) => {
        setAuthMode("login");
        document.getElementById("auth-email").value = e.target.dataset.email;
        document.getElementById("auth-password").value = e.target.dataset.password;
    });
    document.getElementById("btn-logout").addEventListener("click", () => {
        setToken(null);
        state.user = null;
        state.cart = { items: [], total_items: 0, subtotal_cents: 0, subtotal_display: "$0.00" };
        updateAuthUI();
        renderCart();
        switchView("catalog");
        showToast("Signed out");
    });

    document.getElementById("auth-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const email = document.getElementById("auth-email").value.trim();
        const password = document.getElementById("auth-password").value;
        const fullName = document.getElementById("auth-full-name").value.trim();
        const endpoint = state.authMode === "register" ? "/api/v1/auth/register" : "/api/v1/auth/login";
        const payload = state.authMode === "register" ? { email, password, full_name: fullName } : { email, password };

        try {
            const data = await apiRequest(endpoint, { method: "POST", body: JSON.stringify(payload) });
            setToken(data.access_token);
            state.user = data.user;
            updateAuthUI();
            await loadCart();
            closeModal("auth-modal");
            showToast(`Welcome, ${data.user.full_name}`, "success");
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    // Checkout Form
    document.getElementById("checkout-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const formData = new FormData(e.target);
        const payload = Object.fromEntries(formData.entries());
        try {
            const order = await apiRequest("/api/v1/orders", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            closeModal("checkout-modal");
            e.target.reset();
            await loadCart();
            await loadProducts();
            showToast(`Order ${order.order_number} confirmed!`, "success");
            switchView("orders");
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("btn-refresh-orders").addEventListener("click", loadMyOrders);
    document.getElementById("btn-admin-refresh-products").addEventListener("click", loadAdminDashboard);
    document.getElementById("btn-admin-refresh-orders").addEventListener("click", loadAdminDashboard);

    // Admin Forms & Tables
    document.getElementById("admin-category-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const payload = Object.fromEntries(new FormData(e.target).entries());
        try {
            await apiRequest("/api/v1/categories", { method: "POST", body: JSON.stringify(payload) });
            e.target.reset();
            showToast("Category created", "success");
            loadAdminDashboard();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("admin-product-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const raw = Object.fromEntries(new FormData(e.target).entries());
        const payload = {
            name: raw.name,
            sku: raw.sku,
            category_id: Number(raw.category_id),
            price_cents: Math.round(Number(raw.price_dollars) * 100),
            stock_quantity: Number(raw.stock_quantity),
            image_url: raw.image_url,
            description: raw.description,
        };
        try {
            await apiRequest("/api/v1/products", { method: "POST", body: JSON.stringify(payload) });
            e.target.reset();
            showToast("Product created", "success");
            loadAdminDashboard();
            loadProducts();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("admin-products-table").addEventListener("click", async (e) => {
        const restockBtn = e.target.closest(".btn-admin-restock");
        const deleteBtn = e.target.closest(".btn-admin-delete-product");
        try {
            if (restockBtn) {
                await apiRequest(`/api/v1/products/${restockBtn.dataset.id}`, {
                    method: "PATCH",
                    body: JSON.stringify({ stock_quantity: Number(restockBtn.dataset.stock) }),
                });
                showToast("Stock updated", "success");
                loadAdminDashboard();
                loadProducts();
            } else if (deleteBtn) {
                await apiRequest(`/api/v1/products/${deleteBtn.dataset.id}`, { method: "DELETE" });
                showToast("Product deleted", "success");
                loadAdminDashboard();
                loadProducts();
            }
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("admin-orders-table").addEventListener("change", async (e) => {
        const select = e.target.closest(".admin-order-status-select");
        if (!select) return;
        try {
            await apiRequest(`/api/v1/orders/${select.dataset.id}/status`, {
                method: "PATCH",
                body: JSON.stringify({ status: select.value }),
            });
            showToast(`Order status updated to ${select.value}`, "success");
            loadAdminDashboard();
        } catch (err) {
            showToast(err.message, "error");
            loadAdminDashboard();
        }
    });
});
