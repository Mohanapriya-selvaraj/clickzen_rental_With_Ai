# Copyright (c) 2026, ClickZen and contributors
# For license information, please see license.txt

import frappe
import erpnext

from frappe.model.document import Document
from frappe.utils import date_diff, flt, now_datetime


class RentalBooking(Document):
    def validate(self):
        if self.end_date < self.start_date:
            frappe.throw("End date cannot be before start date")

        if not self.rental_items:
            frappe.throw("Add at least one item")

        self.no_of_days = date_diff(self.end_date, self.start_date) + 1
        self.total_rental_amount = 0

        for row in self.rental_items:
            row.amount = flt(row.rent_per_day) * self.no_of_days
            self.total_rental_amount += row.amount

        self.grand_total = (
            self.total_rental_amount
            + flt(self.overdue_amount)
            + flt(self.damage_charges)
        )

    def set_status(self, status):
        for row in self.rental_items:
            frappe.db.set_value(
                "Serial No",
                row.serial_no,
                "custom_rental_status",
                status,
            )

    def on_submit(self):
        self.set_status("Reserved")
        self.db_set("status", "Confirmed")

    def on_cancel(self):
        self.set_status("Available")
        self.db_set("status", "Cancelled")

    @frappe.whitelist()
    def check_out(self, when, conditions):
        self.check_permission("write")

        if self.docstatus != 1:
            frappe.throw("Submit the Rental Booking before checkout.")

        conditions = frappe.parse_json(conditions)

        for row in self.rental_items:
            data = next(
                (item for item in conditions if item.get("name") == row.name),
                None,
            )

            if not data or not data.get("condition"):
                frappe.throw("Enter condition for " + row.item)

            if not data.get("photo"):
                frappe.throw("Upload checkout photo for " + row.item)

            row.db_set({
                "checked_out_on": when,
                "checkout_condition": data.get("condition"),
                "checkout_photo": data.get("photo"),
            })

            frappe.db.set_value(
                "Serial No",
                row.serial_no,
                "custom_rental_status",
                "Checked Out",
            )

        self.db_set("status", "Checked Out")

    @frappe.whitelist()
    def save_checkin_photos(self, photos):
        """Save return photos before running AI comparison."""

        self.check_permission("write")

        if self.docstatus != 1:
            frappe.throw("Rental Booking must be submitted.")

        photos = frappe.parse_json(photos)

        for row in self.rental_items:
            data = next(
                (item for item in photos if item.get("name") == row.name),
                None,
            )

            if not row.checked_out_on:
                frappe.throw("Item has not been checked out: " + row.item)

            if row.checked_in_on:
                frappe.throw("Item is already checked in: " + row.item)

            if not data or not data.get("photo"):
                frappe.throw("Upload check-in photo for " + row.item)

            frappe.db.set_value(
                "Rental Booking Item",
                row.name,
                {
                    "checkin_photo": data.get("photo"),
                    "ai_analysis_result": "",
                    "ai_verification_status": "Pending",
                    "ai_verified_by": None,
                    "ai_verified_on": None,
                },
            )

        return True

    @frappe.whitelist()
    def check_in(self, when, conditions):
        """Complete check-in after AI comparison and employee inspection."""

        self.check_permission("write")

        conditions = frappe.parse_json(conditions)
        total_damage = 0

        for row in self.rental_items:
            data = next(
                (item for item in conditions if item.get("name") == row.name),
                None,
            )

            if not data:
                frappe.throw("Enter return condition for " + row.item)

            if not frappe.db.get_value("Rental Booking Item", row.name, "checkin_photo"):
                frappe.throw("Check-in photo is missing for " + row.item)

            if not frappe.db.get_value("Rental Booking Item", row.name, "ai_analysis_result"):
                frappe.throw("AI comparison is not complete for " + row.item)

            condition = data.get("condition")
            reason = data.get("reason")
            damage = flt(data.get("damage"))

            if not condition:
                frappe.throw("Enter return condition for " + row.item)

            if condition != row.checkout_condition:
                if not reason:
                    frappe.throw("Enter condition change reason for " + row.item)
            else:
                damage = 0

            row.db_set({
                "checked_in_on": when,
                "checkin_condition": condition,
                "condition_change_reason": reason,
                "damage_charges": damage,
                "ai_verification_status": "Confirmed",
                "ai_verified_by": frappe.session.user,
                "ai_verified_on": now_datetime(),
            })

            total_damage += damage

            if condition == "Damaged":
                status = "Under Maintenance"
            else:
                status = "Available"

            frappe.db.set_value(
                "Serial No",
                row.serial_no,
                "custom_rental_status",
                status,
            )

        grace = frappe.db.get_single_value(
            "Rental Settings",
            "grace_period_days",
        )

        returned_date = when
        expected_date = self.end_date
        overdue_days = date_diff(returned_date, expected_date) - grace

        overdue_rate = flt(
            frappe.db.get_single_value(
                "Rental Settings",
                "overdue_charge",
            )
        )

        overdue_amount = overdue_days * overdue_rate

        grand_total = (
            self.total_rental_amount
            + overdue_amount
            + total_damage
        )

        self.db_set({
            "overdue_days": overdue_days,
            "overdue_amount": overdue_amount,
            "damage_charges": total_damage,
            "grand_total": grand_total,
            "status": "Checked In",
        })

    @frappe.whitelist()
    def make_payment(self):
        paid_to = frappe.db.get_single_value(
            "Rental Settings",
            "rental_collection_account",
        )

        pe = frappe.get_doc({
            "doctype": "Payment Entry",
            "payment_type": "Receive",
            "party_type": "Customer",
            "party": self.customer,
            "paid_from": "Debtors - CZ",
            "paid_to": paid_to,
            "paid_amount": flt(self.grand_total),
            "received_amount": flt(self.grand_total),
            "reference_no": self.name,
        })

        pe.insert()
        self.db_set("payment_entry", pe.name)

        return pe.name
