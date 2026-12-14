
import json
import re

import frappe
from frappe.utils import today


COMPANY = "ClickZen"
PRICE_LIST = "Standard Selling"
CURRENCY = "INR"
CUSTOMER_GROUP = "Individual"
TERRITORY = "India"


def get_customer_by_email(email):
    result = frappe.db.sql(
        """
        SELECT dl.link_name AS customer
        FROM `tabContact Email` ce
        INNER JOIN `tabContact` c
            ON c.name = ce.parent
        INNER JOIN `tabDynamic Link` dl
            ON dl.parent = c.name
            AND dl.parenttype = 'Contact'
            AND dl.link_doctype = 'Customer'
        WHERE LOWER(ce.email_id) = LOWER(%s)
        LIMIT 1
        """,
        email,
        as_dict=True
    )

    if result:
        return result[0].customer

    return None


def get_or_create_customer(name, email):
    customer_name = get_customer_by_email(email)

    if customer_name:
        customer = frappe.get_doc("Customer", customer_name)

        if customer.disabled:
            frappe.throw("This customer account is disabled.")

        return customer

    customer = frappe.new_doc("Customer")
    customer.customer_name = name
    customer.customer_type = "Individual"
    customer.customer_group = CUSTOMER_GROUP
    customer.territory = TERRITORY
    customer.default_currency = CURRENCY
    customer.default_price_list = PRICE_LIST
    customer.insert(ignore_permissions=True)

    return customer


def create_or_update_contact(customer, name, email, phone):
    contact_result = frappe.db.sql(
        """
        SELECT DISTINCT c.name
        FROM `tabContact` c
        INNER JOIN `tabContact Email` ce
            ON ce.parent = c.name
        INNER JOIN `tabDynamic Link` dl
            ON dl.parent = c.name
            AND dl.parenttype = 'Contact'
            AND dl.link_doctype = 'Customer'
            AND dl.link_name = %s
        WHERE LOWER(ce.email_id) = LOWER(%s)
        LIMIT 1
        """,
        (customer.name, email),
        as_dict=True
    )

    if contact_result:
        contact = frappe.get_doc("Contact", contact_result[0].name)
    else:
        contact = frappe.new_doc("Contact")
        contact.first_name = name

        contact.append("email_ids", {
            "email_id": email,
            "is_primary": 1
        })

        contact.append("phone_nos", {
            "phone": phone,
            "is_primary_phone": 1,
            "is_primary_mobile_no": 1
        })

        contact.append("links", {
            "link_doctype": "Customer",
            "link_name": customer.name
        })

        contact.insert(ignore_permissions=True)
        return contact

    existing_phones = [
        row.phone for row in contact.phone_nos
    ]

    if phone not in existing_phones:
        contact.append("phone_nos", {
            "phone": phone
        })

    contact.save(ignore_permissions=True)

    return contact


def create_shipping_address(customer, name, email, phone,
                            address, city, state, pincode):

    doc = frappe.new_doc("Address")
    doc.address_title = name
    doc.address_type = "Shipping"
    doc.address_line1 = address
    doc.city = city
    doc.state = state
    doc.pincode = pincode
    doc.country = "India"
    doc.email_id = email
    doc.phone = phone
    doc.is_shipping_address = 1

    doc.append("links", {
        "link_doctype": "Customer",
        "link_name": customer.name
    })

    doc.insert(ignore_permissions=True)

    return doc


def get_validated_cart(cart_items):
    if isinstance(cart_items, str):
        try:
            cart_items = json.loads(cart_items)
        except (ValueError, TypeError):
            frappe.throw("Invalid cart data.")

    if not isinstance(cart_items, list) or not cart_items:
        frappe.throw("Your cart is empty.")

    if len(cart_items) > 20:
        frappe.throw("Too many different products in one order.")

    validated_items = []
    seen_items = set()

    for row in cart_items:
        if not isinstance(row, dict):
            frappe.throw("Invalid cart item.")

        item_code = str(row.get("item_code", "")).strip()

        if not item_code or item_code in seen_items:
            frappe.throw("Invalid or duplicate product in cart.")

        seen_items.add(item_code)

        try:
            quantity = int(row.get("quantity"))
        except (ValueError, TypeError):
            frappe.throw("Invalid product quantity.")

        if quantity < 1 or quantity > 100:
            frappe.throw("Quantity must be between 1 and 100.")

        item = frappe.db.get_value(
            "Item",
            item_code,
            [
                "name",
                "item_name",
                "stock_uom",
                "disabled",
                "is_sales_item",
                "has_variants",
                "is_stock_item",
                "custom_allow_rental"
            ],
            as_dict=True
        )

        if (
            not item
            or item.disabled
            or not item.is_sales_item
            or item.has_variants
            or not item.is_stock_item
            or item.custom_allow_rental
        ):
            frappe.throw(
                f"Product {item_code} is not available for sale."
            )

        price = frappe.db.get_value(
            "Item Price",
            {
                "item_code": item_code,
                "price_list": PRICE_LIST,
                "selling": 1
            },
            ["price_list_rate", "currency"],
            as_dict=True
        )

        if not price or price.currency != CURRENCY:
            frappe.throw(
                f"Valid INR selling price not found for {item_code}."
            )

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
            frappe.throw(
                f"Default warehouse is missing for {item_code}."
            )

        warehouse_company = frappe.db.get_value(
            "Warehouse",
            warehouse,
            "company"
        )

        if warehouse_company != COMPANY:
            frappe.throw(
                f"Invalid warehouse configuration for {item_code}."
            )

        validated_items.append({
            "item_code": item.name,
            "item_name": item.item_name,
            "qty": quantity,
            "uom": item.stock_uom,
            "conversion_factor": 1,
            "warehouse": warehouse,
            "rate": price.price_list_rate,
            "price_list_rate": price.price_list_rate
        })

    return validated_items


@frappe.whitelist(allow_guest=True)
def place_order(
    customer_name,
    customer_email,
    customer_phone,
    delivery_address,
    city,
    state,
    pincode,
    cart_items
):
    if frappe.request.method != "POST":
        frappe.throw("Only POST requests are allowed.")

    customer_name = str(customer_name or "").strip()
    customer_email = str(customer_email or "").strip().lower()
    customer_phone = str(customer_phone or "").strip()
    delivery_address = str(delivery_address or "").strip()
    city = str(city or "").strip()
    state = str(state or "").strip()
    pincode = str(pincode or "").strip()

    if not all([
        customer_name,
        customer_email,
        customer_phone,
        delivery_address,
        city,
        state,
        pincode
    ]):
        frappe.throw("Please fill in all checkout fields.")

    if len(customer_name) > 140:
        frappe.throw("Customer name is too long.")

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", customer_email):
        frappe.throw("Please enter a valid email address.")

    if len(customer_phone) > 30:
        frappe.throw("Invalid phone number.")

    if len(pincode) > 20:
        frappe.throw("Invalid postal code.")

    company_currency = frappe.db.get_value(
        "Company",
        COMPANY,
        "default_currency"
    )

    if company_currency != CURRENCY:
        frappe.throw("Company currency configuration is incorrect.")

    validated_items = get_validated_cart(cart_items)

    customer = get_or_create_customer(
        customer_name,
        customer_email
    )

    create_or_update_contact(
        customer,
        customer_name,
        customer_email,
        customer_phone
    )

    address = create_shipping_address(
        customer,
        customer_name,
        customer_email,
        customer_phone,
        delivery_address,
        city,
        state,
        pincode
    )

    order = frappe.new_doc("Sales Order")

    order.company = COMPANY
    order.customer = customer.name
    order.order_type = "Sales"
    order.transaction_date = today()
    order.delivery_date = today()
    order.currency = CURRENCY
    order.conversion_rate = 1
    order.selling_price_list = PRICE_LIST
    order.price_list_currency = CURRENCY
    order.plc_conversion_rate = 1
    order.shipping_address_name = address.name

    for item in validated_items:
        order.append("items", item)

    order.set_missing_values()

    # Reapply server-validated prices.
    for row, item in zip(order.items, validated_items):
        row.rate = item["rate"]
        row.price_list_rate = item["price_list_rate"]
        row.warehouse = item["warehouse"]

    order.calculate_taxes_and_totals()
    order.insert(ignore_permissions=True)

    return {
        "success": True,
        "sales_order": order.name,
        "status": order.status,
        "customer": customer.name,
        "grand_total": order.grand_total,
        "currency": order.currency,
        "message": "Your order has been created successfully."
    }
