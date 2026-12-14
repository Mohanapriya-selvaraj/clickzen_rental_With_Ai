
function getCart() {
    try {
        return JSON.parse(localStorage.getItem("clickzen_cart") || "[]");
    } catch (error) {
        return [];
    }
}

function saveCart(cart) {
    localStorage.setItem("clickzen_cart", JSON.stringify(cart));
}

function loadCart() {
    const container = document.getElementById("cart-items");
    if (!container) return;

    const cart = getCart();

    if (cart.length === 0) {
        container.innerHTML = `
            <div class="empty-cart">
                <h3>Your cart is empty</h3>
                <p>Add some photography equipment to continue.</p>
                <button onclick="window.location.href='/shop'">
                    Continue Shopping
                </button>
            </div>
        `;
        return;
    }

    let total = 0;

    const rows = cart.map((item, index) => {
        const price = Number(item.price) || 0;
        const quantity = Math.max(1, Math.floor(Number(item.quantity) || 1));
        const amount = price * quantity;

        total += amount;

        return `
            <div class="cart-item">
                <img
                    src="${escapeHTML(item.image || '/assets/frappe/images/ui-states/image-placeholder.png')}"
                    alt="${escapeHTML(item.item_name)}"
                >

                <div class="cart-item-info">
                    <h3>${escapeHTML(item.item_name)}</h3>
                    <p>₹${price.toLocaleString("en-IN")}</p>

                    <label>
                        Quantity:
                        <input
                            type="number"
                            min="1"
                            max="100"
                            step="1"
                            value="${quantity}"
                            onchange="updateQuantity(${index}, this.value)"
                        >
                    </label>
                </div>

                <div class="cart-item-total">
                    <h3>₹${amount.toLocaleString("en-IN")}</h3>

                    <button onclick="removeItem(${index})">
                        Remove
                    </button>
                </div>
            </div>
        `;
    }).join("");

    container.innerHTML = `
        <div class="cart-list">
            ${rows}
        </div>

        <div class="cart-summary">
            <h2>Order Summary</h2>
            <h3>Total: ₹${total.toLocaleString("en-IN")}</h3>

            <button onclick="window.location.href='/checkout'">
                Proceed to Checkout
            </button>

            <button onclick="window.location.href='/shop'">
                Continue Shopping
            </button>
        </div>
    `;
}

function updateQuantity(index, value) {
    const quantity = Number(value);

    if (!Number.isInteger(quantity) || quantity < 1 || quantity > 100) {
        alert("Please enter a quantity between 1 and 100.");
        loadCart();
        return;
    }

    const cart = getCart();
    if (!cart[index]) return;

    cart[index].quantity = quantity;
    saveCart(cart);
    loadCart();
}

function removeItem(index) {
    const cart = getCart();
    cart.splice(index, 1);
    saveCart(cart);
    loadCart();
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
    document.addEventListener("DOMContentLoaded", loadCart);
} else {
    loadCart();
}
