(function () {
    function updateNavCartCount() {
        var total = 0;
        try {
            var cart = JSON.parse(localStorage.getItem("clickzen_cart") || "[]");
            if (Array.isArray(cart)) {
                cart.forEach(function (item) {
                    total += Number(item.quantity) || 0;
                });
            }
        } catch (e) {
            total = 0;
        }

        var badge = document.getElementById("cz-nav-cart-count");
        if (badge) {
            badge.textContent = total;
            badge.style.display = total > 0 ? "inline-block" : "none";
        }
    }

    // Make it available to other scripts, and run when the page loads
    window.czUpdateNavCartCount = updateNavCartCount;
    updateNavCartCount();

    // Update if the cart changes in another browser tab
    window.addEventListener("storage", updateNavCartCount);
})();
