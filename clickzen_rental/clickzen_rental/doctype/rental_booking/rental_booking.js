frappe.ui.form.on("Rental Booking", {
    setup(frm) {
        frm.set_query("item", "rental_items", function() {
            return {
                filters: {
                    custom_allow_rental: 1
                }
            };
        });

        frm.set_query("serial_no", "rental_items", function(doc, cdt, cdn) {
            return {
                filters: {
                    item_code: locals[cdt][cdn].item,
                    custom_rental_status: "Available"
                }
            };
        });
    },

    refresh(frm) {
        if (frm.doc.docstatus !== 1) return;

        const rows = frm.doc.rental_items || [];

        if (rows.some(row => !row.checked_out_on)) {
            frm.add_custom_button("Check Out", () => ask(frm, true));
        } else if (rows.some(row => !row.checked_in_on)) {
            frm.add_custom_button("Check In", () => ask(frm, false));
        } else if (!frm.doc.payment_entry) {
            frm.add_custom_button("Make Payment", function() {
                frm.call({
                    method: "make_payment",
                    doc: frm.doc
                }).then(function(r) {
                    if (r.message) {
                        frappe.set_route("Form", "Payment Entry", r.message);
                    }
                });
            });
        } else {
            frm.add_custom_button("Open Payment Entry", function() {
                frappe.set_route("Form", "Payment Entry", frm.doc.payment_entry);
            });
        }
    }
});


function upload_photo(dialog, html_fieldname, fieldname, callback) {
    const html_field = dialog.get_field(html_fieldname);
    const wrapper = html_field.$wrapper.empty();

    new frappe.ui.FileUploader({
        wrapper: wrapper,
        doctype: "Rental Booking",
        docname: dialog.frm.doc.name,
        fieldname: fieldname,
        allow_multiple: false,
        allow_take_photo: true,
        restrictions: {
            allowed_file_types: ["image/*"]
        },
        on_success(file_doc) {
            callback(file_doc.file_url);
            frappe.show_alert({
                message: "Photo uploaded successfully",
                indicator: "green"
            });
        }
    });
}


function ask(frm, is_out) {
    const rows = frm.doc.rental_items || [];

    const pending = rows.filter(row =>
        is_out ? !row.checked_out_on : !row.checked_in_on
    );

    if (!pending.length) return;

    const fields = [
        {
            fieldname: "when",
            fieldtype: "Datetime",
            label: is_out ? "Check Out Date/Time" : "Return Date/Time",
            default: frappe.datetime.now_datetime(),
            reqd: 1
        }
    ];

    pending.forEach((row, i) => {
        fields.push({
            fieldtype: "Section Break",
            label: row.item + " - " + row.serial_no
        });

        if (is_out) {
            fields.push({
                fieldname: "condition_" + i,
                fieldtype: "Select",
                label: "Checkout Condition",
                options: "\nExcellent\nGood\nAverage\nPoor\nDamaged",
                reqd: 1
            });
        }

        fields.push({
            fieldname: "photo_upload_" + i,
            fieldtype: "HTML",
            label: is_out ? "Checkout Photo" : "Check-in Photo"
        });

        fields.push({
            fieldname: "photo_" + i,
            fieldtype: "Data",
            hidden: 1,
            reqd: 1
        });
    });

    const dialog = new frappe.ui.Dialog({
        title: is_out ? "Check Out Items" : "Check In Items",
        fields: fields,

        primary_action_label: "Confirm",

        primary_action(values) {
            const data = [];

            for (let i = 0; i < pending.length; i++) {
                if (!values["photo_" + i]) {
                    frappe.msgprint("Please upload a photo for " + pending[i].item);
                    return;
                }

                data.push({
                    name: pending[i].name,
                    condition: values["condition_" + i],
                    photo: values["photo_" + i]
                });
            }

            dialog.get_primary_btn().prop("disabled", true);

            if (is_out) {
                frm.call({
                    method: "check_out",
                    doc: frm.doc,
                    args: {
                        when: values.when,
                        conditions: JSON.stringify(data)
                    }
                }).then(() => {
                    dialog.hide();
                    frm.reload_doc();
                }).catch(() => {
                    dialog.get_primary_btn().prop("disabled", false);
                });
            } else {
                frm.call({
                    method: "save_checkin_photos",
                    doc: frm.doc,
                    args: {
                        photos: JSON.stringify(data)
                    }
                }).then(() => {
                    dialog.hide();
                    run_ai_comparison(frm, pending, values.when);
                }).catch(() => {
                    dialog.get_primary_btn().prop("disabled", false);
                });
            }
        }
    });

    dialog.frm = frm;
    dialog.show();

    pending.forEach((row, i) => {
        upload_photo(
            dialog,
            "photo_upload_" + i,
            is_out ? "checkout_photo" : "checkin_photo",
            function(url) {
                dialog.set_value("photo_" + i, url);
            }
        );
    });
}


function run_ai_comparison(frm, rows, when) {
    let index = 0;
    const results = [];

    function analyze_next() {
        if (index >= rows.length) {
            show_employee_inspection(frm, results, when);
            return;
        }

        const row = rows[index];

        frappe.call({
            method: "clickzen_rental.ai_damage_comparison.analyze_equipment_damage",
            args: {
                rental_booking_item: row.name
            },
            freeze: true,
            freeze_message: "AI is comparing " + row.item + " photos..."
        }).then(r => {
            if (!r.message) {
                frappe.msgprint("AI did not return a result for " + row.item);
                return;
            }

            results.push({
                name: row.name,
                item: row.item,
                serial_no: row.serial_no,
                result: r.message.result
            });

            index++;
            analyze_next();
        });
    }

    analyze_next();
}


function show_employee_inspection(frm, results, when) {
    const fields = [];

    results.forEach((row, i) => {
        fields.push({
            fieldtype: "Section Break",
            label: row.item + " - " + row.serial_no
        });

        fields.push({
            fieldname: "ai_result_" + i,
            fieldtype: "Text Editor",
            label: "AI Comparison Suggestion",
            read_only: 1,
            default: frappe.utils.escape_html(row.result)
        });

        fields.push({
            fieldname: "condition_" + i,
            fieldtype: "Select",
            label: "Employee Verified Condition",
            options: "\nExcellent\nGood\nAverage\nPoor\nDamaged",
            reqd: 1
        });

        fields.push({
            fieldname: "reason_" + i,
            fieldtype: "Small Text",
            label: "Condition Change Reason"
        });

        fields.push({
            fieldname: "damage_" + i,
            fieldtype: "Currency",
            label: "Damage Charge"
        });
    });

    const dialog = new frappe.ui.Dialog({
        title: "AI Suggestion - Employee Inspection",
        fields: fields,
        primary_action_label: "Confirm Check In",

        primary_action(values) {
            const conditions = [];

            for (let i = 0; i < results.length; i++) {
                if (!values["condition_" + i]) {
                    frappe.msgprint("Please select the inspected condition.");
                    return;
                }

                conditions.push({
                    name: results[i].name,
                    condition: values["condition_" + i],
                    reason: values["reason_" + i],
                    damage: values["damage_" + i] || 0
                });
            }

            dialog.get_primary_btn().prop("disabled", true);

            frm.call({
                method: "check_in",
                doc: frm.doc,
                args: {
                    when: when,
                    conditions: JSON.stringify(conditions)
                }
            }).then(() => {
                dialog.hide();
                frm.reload_doc();
            }).catch(() => {
                dialog.get_primary_btn().prop("disabled", false);
            });
        }
    });

    dialog.show();

    results.forEach((row, i) => {
        dialog.set_value("ai_result_" + i, row.result);
    });
}
