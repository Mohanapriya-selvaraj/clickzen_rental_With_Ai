function getCart() {
    try {
        return JSON.parse(localStorage.getItem("clickzen_cart") || "[]");
    } catch (error) {
        return [];
    }
}

function showToast(message, isError) {
    let toast = document.getElementById("cz-toast");

    if (!toast) {
        toast = document.createElement("div");
        toast.id = "cz-toast";
        document.body.appendChild(toast);
    }

    toast.textContent = message;
    toast.className = "cz-toast cz-toast-show" + (isError ? " cz-toast-error" : "");

    clearTimeout(window.czToastTimer);
    window.czToastTimer = setTimeout(function () {
        toast.className = "cz-toast";
    }, 2500);
}

function loadProductDetails() {
    const container = document.getElementById("product-details");

    if (!container) return;

    const params = new URLSearchParams(window.location.search);
    const itemCode = params.get("item_code");

    if (!itemCode) {
        container.innerHTML = "<p>Product not selected.</p>";
        return;
    }

    fetch(
        "/api/method/clickzen_rental.api.shop.get_product_details?item_code=" +
        encodeURIComponent(itemCode)
    )
        .then(response => response.json())
        .then(result => {
            const product = result.message;

            if (!product || !product.item_code) {
                throw new Error("Product not found.");
            }

            const stock = Math.floor(Number(product.stock_qty) || 0);
            const soldOut = stock < 1;
            const maxQty = Math.min(100, stock);

            container.innerHTML = `
                <div class="pd-breadcrumb">
                    <a href="/shop">← Back to Store</a>
                </div>

                <div class="product-detail-card${soldOut ? " sold-out" : ""}">

                    <div class="product-detail-image">
                        ${soldOut ? '<div class="sold-out-ribbon">SOLD OUT</div>' : ""}
                        <img
                            src="${escapeHTML(product.image || '/assets/frappe/images/ui-states/image-placeholder.png')}"
                            alt="${escapeHTML(product.item_name)}"
                        >
                    </div>

                    <div class="product-detail-info">
                        <span class="pd-category">${escapeHTML(product.item_group)}</span>

                        <h1>${escapeHTML(product.item_name)}</h1>

                        <div class="pd-price">
                            ${escapeHTML(product.currency)}
                            ${Number(product.price).toLocaleString("en-IN")}
                        </div>

                        <p class="pd-stock ${soldOut ? "pd-stock-out" : "pd-stock-in"}">
                            ${soldOut ? "Currently out of stock" : "In stock (" + stock + " available)"}
                        </p>

                        <p class="pd-description">
                            ${escapeHTML(product.description || "No description available.")}
                        </p>

                        <div class="pd-qty-label">Quantity</div>
                        <div class="qty-stepper">
                            <button type="button" id="pd-minus" aria-label="Decrease quantity" ${soldOut ? "disabled" : ""}>−</button>
                            <input type="number" id="product-quantity"
                                   value="1" min="1" max="${soldOut ? 1 : maxQty}" step="1"
                                   aria-label="Quantity" ${soldOut ? "disabled" : ""}>
                            <button type="button" id="pd-plus" aria-label="Increase quantity" ${soldOut ? "disabled" : ""}>+</button>
                        </div>

                        <div class="pd-actions">
                            <button type="button" id="pd-add" class="pd-btn-primary" ${soldOut ? "disabled" : ""}>
                                ${soldOut ? "Sold Out" : "Add to Cart"}
                            </button>
                            <a href="/cart" class="pd-btn-secondary">Go to Cart</a>
                        </div>
                    </div>

                </div>
            `;

            if (soldOut) return;

            const input = document.getElementById("product-quantity");

            document.getElementById("pd-minus").addEventListener("click", function () {
                input.value = Math.max(1, (Number(input.value) || 1) - 1);
            });

            document.getElementById("pd-plus").addEventListener("click", function () {
                input.value = Math.min(maxQty, (Number(input.value) || 1) + 1);
            });

            document.getElementById("pd-add").addEventListener("click", function () {
                addToCart(product, maxQty);
            });
        })
        .catch(error => {
            console.error("Product details error:", error);
            container.innerHTML = "<p>Unable to load product details.</p>";
        });
}

function addToCart(product, maxQty) {
    const quantity = Number(document.getElementById("product-quantity").value);

    if (!Number.isInteger(quantity) || quantity < 1 || quantity > maxQty) {
        showToast("Please enter a quantity between 1 and " + maxQty + ".", true);
        return;
    }

    const cart = getCart();
    const existingItem = cart.find(item => item.item_code === product.item_code);

    if (existingItem) {
        if (existingItem.quantity + quantity > maxQty) {
            showToast("Only " + maxQty + " available. You already have " +
                      existingItem.quantity + " in your cart.", true);
            return;
        }
        existingItem.quantity += quantity;
    } else {
        cart.push({
            item_code: product.item_code,
            item_name: product.item_name,
            price: Number(product.price),
            image: product.image || "",
            quantity: quantity
        });
    }

    localStorage.setItem("clickzen_cart", JSON.stringify(cart));

    if (window.czUpdateNavCartCount) {
        window.czUpdateNavCartCount();
    }

    showToast("✓ Added to cart");
}

function escapeHTML(value) {
    return String(value || "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", loadProductDetails);
} else {
    loadProductDetails();
}
