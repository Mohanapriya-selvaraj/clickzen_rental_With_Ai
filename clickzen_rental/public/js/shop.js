function updateCartCount() {
    if (window.czUpdateNavCartCount) {
        window.czUpdateNavCartCount();
    }
}

function loadProducts() {
    const productList = document.getElementById("product-list");

    if (!productList) return;

    productList.innerHTML = "<p>Loading products...</p>";

    fetch("/api/method/clickzen_rental.api.shop.get_products")
        .then(response => response.json())
        .then(result => {
            const products = result.message || [];

            if (!products.length) {
                productList.innerHTML = "<p>No products available.</p>";
                return;
            }

            productList.innerHTML = products.map(product => {
                const soldOut = !(Number(product.stock_qty) > 0);
                const detailUrl = "/product?item_code=" +
                    encodeURIComponent(product.item_code);
                const imageSrc = escapeHTML(
                    product.image || "/assets/frappe/images/ui-states/image-placeholder.png"
                );
                const name = escapeHTML(product.item_name);

                const imageBlock = soldOut
                    ? `<div class="product-image-link"><img src="${imageSrc}" alt="${name}"></div>`
                    : `<a class="product-image-link" href="${detailUrl}"><img src="${imageSrc}" alt="${name}"></a>`;

                const titleBlock = soldOut
                    ? name
                    : `<a href="${detailUrl}">${name}</a>`;

                const actionBlock = soldOut
                    ? `<span class="view-product-button view-disabled">Sold Out</span>`
                    : `<a class="view-product-button" href="${detailUrl}">View Details</a>`;

                return `
                <div class="product-card${soldOut ? " sold-out" : ""}">
                    ${soldOut ? '<div class="sold-out-ribbon">SOLD OUT</div>' : ""}
                    ${imageBlock}

                    <div class="product-card-body">
                        <span class="product-category">${escapeHTML(product.item_group)}</span>
                        <h3>${titleBlock}</h3>
                        <div class="product-price">₹${Number(product.price).toLocaleString("en-IN")}</div>
                        <div class="product-actions">
                            ${actionBlock}
                        </div>
                    </div>
                </div>
                `;
            }).join("");

            updateCartCount();
        })
        .catch(error => {
            console.error("Product loading error:", error);
            productList.innerHTML = "<p>Unable to load products.</p>";
        });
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

document.addEventListener("DOMContentLoaded", loadProducts);
