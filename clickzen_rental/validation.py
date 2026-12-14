
import frappe


def validate_item(doc, method=None):

    if doc.is_sales_item and doc.custom_allow_rental:
        frappe.throw(
            "An Item cannot be enabled for both Sales and Rental."
        )

    if doc.custom_allow_rental and doc.custom_rent_per_day <= 0:
        frappe.throw(
            "Rent Per Day must be greater than zero."
        )



