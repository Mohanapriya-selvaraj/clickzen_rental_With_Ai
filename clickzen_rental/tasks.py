import frappe
from frappe.utils import today, add_days


def daily_rental_job():

    bookings = frappe.get_all(
        "Rental Booking",
        filters={
            "docstatus": 1,
            "status": "Checked Out",
            "end_date": add_days(today(), 1)
        },
        fields=["name", "customer", "customer_email", "end_date"]
    )

    for b in bookings:
        if b.customer_email:
            frappe.sendmail(
                recipients=[b.customer_email],
                subject="Rental Return Reminder",
                message=f"""
                Dear {b.customer},

                Your booking {b.name} is due for return on {b.end_date}.
                Please return the equipment on time to avoid overdue charges.

                Thank you,
                ClickZen Rental Team
                """
            )

    overdue = frappe.get_all(
        "Rental Booking",
        filters={
            "docstatus": 1,
            "status": "Checked Out",
            "end_date": ["<", today()]
        },
        pluck="name"
    )

    for name in overdue:
        frappe.db.set_value("Rental Booking", name, "status", "Overdue")

