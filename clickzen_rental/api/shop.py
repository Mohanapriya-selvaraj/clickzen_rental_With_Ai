import frappe


COMPANY = "ClickZen"


def get_stock_qty(item_code):
    """Return the stock quantity in the item's default warehouse
    for the ClickZen company (the same warehouse checkout uses)."""
    warehouse = frappe.db.get_value(
        "Item Default",
        {
            "parent": item_code,
            "parenttype": "Item",
            "company": COMPANY
        },
        "default_warehouse"
    )

    if not warehouse:
        return 0

    qty = frappe.db.get_value(
        "Bin",
        {
            "item_code": item_code,
            "warehouse": warehouse
        },
        "actual_qty"
    )

    return max(float(qty or 0), 0)


@frappe.whitelist(allow_guest=True)
def get_products():
    items = frappe.get_all(
        "Item",
        filters={
            "disabled": 0,
            "is_sales_item": 1,
            "has_variants": 0,
            "custom_allow_rental": 0
        },
        fields=[
            "name",
            "item_name",
            "item_group",
            "image",
            "description"
        ],
        order_by="item_name asc"
    )

    products = []

    for item in items:
        price = frappe.db.get_value(
            "Item Price",
            {
                "item_code": item.name,
                "price_list": "Standard Selling",
                "selling": 1
            },
            ["price_list_rate", "currency"],
            as_dict=True
        )

        if not price:
            continue

        products.append({
            "item_code": item.name,
            "item_name": item.item_name,
            "item_group": item.item_group,
            "image": item.image,
            "description": item.description,
            "price": price.price_list_rate,
            "currency": price.currency,
            "stock_qty": get_stock_qty(item.name)
        })

    return products


@frappe.whitelist(allow_guest=True)
def get_product_details(item_code):
    if not item_code:
        frappe.throw("Product code is required.")

    item = frappe.db.get_value(
        "Item",
        item_code,
        [
            "name",
            "item_name",
            "item_group",
            "image",
            "description",
            "disabled",
            "is_sales_item",
            "has_variants",
            "custom_allow_rental"
        ],
        as_dict=True
    )

    if (
        not item
        or item.disabled
        or not item.is_sales_item
        or item.has_variants
        or item.custom_allow_rental
    ):
        frappe.throw("Product is not available.")

    price = frappe.db.get_value(
        "Item Price",
        {
            "item_code": item_code,
            "price_list": "Standard Selling",
            "selling": 1
        },
        ["price_list_rate", "currency"],
        as_dict=True
    )

    if not price:
        frappe.throw("Product price is not available.")

    return {
        "item_code": item.name,
        "item_name": item.item_name,
        "item_group": item.item_group,
        "image": item.image,
        "description": item.description,
        "price": price.price_list_rate,
        "currency": price.currency,
        "stock_qty": get_stock_qty(item.name)
    }
