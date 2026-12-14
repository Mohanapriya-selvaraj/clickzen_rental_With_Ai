# Copyright (c) 2026, Mohanapriya S and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import getdate, today, get_first_day


def execute(filters=None):
    filters = frappe._dict(filters or {})

    # Default filters
    from_date = filters.get("from_date") or get_first_day(today())
    to_date = filters.get("to_date") or today()
    customer = filters.get("customer") or None

    # Validate date range
    if getdate(from_date) > getdate(to_date):
        frappe.throw("From Date cannot be later than To Date.")

    # Fetch overdue rental equipment
    data = frappe.db.sql("""
        SELECT
            b.name AS booking,
            b.customer,
            b.customer_email,
            i.item,
            i.serial_no,
            b.end_date,
            DATEDIFF(CURDATE(), b.end_date) AS days_overdue,
            b.status

        FROM `tabRental Booking` b

        INNER JOIN `tabRental Booking Item` i
            ON i.parent = b.name
            AND i.parenttype = 'Rental Booking'
            AND i.parentfield = 'rental_items'

        WHERE
            b.docstatus = 1
            AND b.status IN ('Checked Out', 'Overdue')
            AND b.end_date < CURDATE()
            AND b.end_date BETWEEN %(from_date)s AND %(to_date)s
            AND (
                %(customer)s IS NULL
                OR b.customer = %(customer)s
            )

        ORDER BY b.end_date ASC
    """, {
        "from_date": from_date,
        "to_date": to_date,
        "customer": customer
    }, as_dict=True)

    # Report columns
    columns = [
        {
            "label": "Rental Booking",
            "fieldname": "booking",
            "fieldtype": "Link",
            "options": "Rental Booking",
            "width": 170
        },
        {
            "label": "Customer",
            "fieldname": "customer",
            "fieldtype": "Link",
            "options": "Customer",
            "width": 170
        },
        {
            "label": "Customer Email",
            "fieldname": "customer_email",
            "fieldtype": "Data",
            "width": 220
        },
        {
            "label": "Equipment",
            "fieldname": "item",
            "fieldtype": "Link",
            "options": "Item",
            "width": 170
        },
        {
            "label": "Serial Number",
            "fieldname": "serial_no",
            "fieldtype": "Link",
            "options": "Serial No",
            "width": 150
        },
        {
            "label": "Expected Return",
            "fieldname": "end_date",
            "fieldtype": "Date",
            "width": 140
        },
        {
            "label": "Days Overdue",
            "fieldname": "days_overdue",
            "fieldtype": "Int",
            "width": 140
        },
        {
            "label": "Booking Status",
            "fieldname": "status",
            "fieldtype": "Data",
            "width": 150
        }
    ]

    # Summary calculations
    total_bookings = len(set(row.booking for row in data))
    total_equipment = len(data)

    maximum_overdue = max(
        (row.days_overdue for row in data),
        default=0
    )

    # Summary cards
    report_summary = [
        {
            "label": "Overdue Bookings",
            "value": total_bookings,
            "indicator": "Red",
            "datatype": "Int"
        },
        {
            "label": "Overdue Equipment",
            "value": total_equipment,
            "indicator": "Orange",
            "datatype": "Int"
        },
        {
            "label": "Maximum Overdue Days",
            "value": maximum_overdue,
            "indicator": "Red",
            "datatype": "Int"
        }
    ]

    # Group equipment by overdue days
    bucket_1_4 = sum(
        1 for row in data
        if 1 <= row.days_overdue <= 4
    )

    bucket_5_9 = sum(
        1 for row in data
        if 5 <= row.days_overdue <= 9
    )

    bucket_10_plus = sum(
        1 for row in data
        if row.days_overdue >= 10
    )

    # Blue bar chart
    chart = {
        "data": {
            "labels": [
                "1–4 Days",
                "5–9 Days",
                "10+ Days"
            ],
            "datasets": [
                {
                    "name": "Overdue Equipment",
                    "values": [
                        bucket_1_4,
                        bucket_5_9,
                        bucket_10_plus
                    ]
                }
            ]
        },
        "type": "bar",
        "colors": ["#2490EF"]
    }

    return columns, data, None, chart, report_summary
