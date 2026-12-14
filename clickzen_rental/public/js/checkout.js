
function getCheckoutCart() {
    try {
        return JSON.parse(localStorage.getItem("clickzen_cart") || "[]");
    } catch (error) {
        return [];
    }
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

// Display cart products and total amount.
function loadCheckoutSummary() {
    const summary = document.getElementById("checkout-summary");
    const submitButton = document.querySelector(
        "#checkout-form button[type='submit']"
    );

    if (!summary) return;

    const cart = getCheckoutCart();

    if (!cart.length) {
        summary.innerHTML = `
            <h2>Order Summary</h2>
            <p>Your cart is empty.</p>

            <button onclick="window.location.href='/shop'">
                Continue Shopping
            </button>
        `;

        if (submitButton) {
            submitButton.disabled = true;
        }

        return;
    }

    let total = 0;

    const rows = cart.map(item => {
        const price = Number(item.price) || 0;
        const quantity = Number(item.quantity) || 1;
        const amount = price * quantity;

        total += amount;

        return `
            <div class="checkout-item">
                <span>
                    ${escapeHTML(item.item_name)} × ${quantity}
                </span>

                <strong>
                    ₹${amount.toLocaleString("en-IN")}
                </strong>
            </div>
        `;
    }).join("");

    summary.innerHTML = `
        <h2>Order Summary</h2>

        ${rows}

        <hr>

        <h3>
            Total: ₹${total.toLocaleString("en-IN")}
        </h3>
    `;

    if (submitButton) {
        submitButton.disabled = false;
    }
}

// Display successful order confirmation.
function showOrderConfirmation(result) {
    localStorage.removeItem("clickzen_cart");

    const checkout = document.querySelector(".clickzen-checkout");

    if (!checkout) return;

    checkout.innerHTML = `
        <div class="order-success">

            <div class="success-icon">✓</div>

            <h1>Thank You for Your Order!</h1>

            <p>
                Your order has been successfully placed with ClickZen.
            </p>

            <div class="order-confirmation-card">

                <h2>Order Confirmation</h2>

                <p>Order Number</p>

                <h2 class="order-number">
                    ${escapeHTML(result.sales_order)}
                </h2>

                <hr>

                <div class="confirmation-detail">
                    <span>Order Amount</span>

                    <strong>
                        ${escapeHTML(result.currency)}
                        ${Number(result.grand_total).toLocaleString("en-IN")}
                    </strong>
                </div>

                <div class="confirmation-detail">
                    <span>Order Status</span>

                    <strong>
                        ${escapeHTML(result.status)}
                    </strong>
                </div>

            </div>

            <p class="order-note">
                Your order has been recorded successfully.
                Our team will process it next.
            </p>

            <button onclick="window.location.href='/shop'">
                Continue Shopping
            </button>

        </div>
    `;

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });
}

// Submit checkout details to ERPNext.
function submitCheckout(event) {
    event.preventDefault();

    const cart = getCheckoutCart();

    if (!cart.length) {
        alert("Your cart is empty.");
        return;
    }

    const submitButton = document.querySelector(
        "#checkout-form button[type='submit']"
    );

    if (!submitButton) return;

    submitButton.disabled = true;
    submitButton.textContent = "Placing Order...";

    const args = {
        customer_name: document.getElementById("customer-name").value.trim(),

        customer_email: document.getElementById("customer-email").value.trim(),

        customer_phone: document.getElementById("customer-phone").value.trim(),

        delivery_address: document.getElementById("delivery-address").value.trim(),

        city: document.getElementById("delivery-city").value.trim(),

        state: document.getElementById("delivery-state").value.trim(),

        pincode: document.getElementById("delivery-pincode").value.trim(),

        // Send only item codes and quantities.
        // Backend fetches actual prices from ERPNext.
        cart_items: JSON.stringify(
            cart.map(item => ({
                item_code: item.item_code,
                quantity: item.quantity
            }))
        )
    };

    frappe.call({
        method: "clickzen_rental.api.checkout.place_order",

        args: args,

        callback: function(response) {
            const result = response.message;

            if (result && result.success) {
                showOrderConfirmation(result);
            } else {
                alert(
                    result?.message ||
                    "Unable to place your order. Please try again."
                );

                submitButton.disabled = false;
                submitButton.textContent = "Place Order";
            }
        },

        error: function(error) {
            console.error("Checkout error:", error);

            alert(
                "Unable to place your order. Please check your details and try again."
            );

            submitButton.disabled = false;
            submitButton.textContent = "Place Order";
        }
    });
}

// Initialize checkout page.
document.addEventListener("DOMContentLoaded", function() {

    loadCheckoutSummary();

    const form = document.getElementById("checkout-form");

    if (form) {
        form.addEventListener("submit", submitCheckout);
    }

});
