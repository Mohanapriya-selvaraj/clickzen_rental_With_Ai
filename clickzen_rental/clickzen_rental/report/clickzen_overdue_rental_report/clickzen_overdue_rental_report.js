// Copyright (c) 2026, Mohanapriya S and contributors
// For license information, please see license.txt




frappe.query_reports["ClickZen Overdue Rental Report"] = {

    // Report filters
    filters: [
        {
            fieldname: "customer",
            label: "Customer",
            fieldtype: "Link",
            options: "Customer"
        },
        {
            fieldname: "from_date",
            label: "From Date",
            fieldtype: "Date",
            default: frappe.datetime.month_start(),
            reqd: 1
        },
        {
            fieldname: "to_date",
            label: "To Date",
            fieldtype: "Date",
            default: frappe.datetime.get_today(),
            reqd: 1
        }
    ],

    // Use full available table width
    get_datatable_options(options) {
        options.layout = "fluid";
        return options;
    },

    // Colour Days Overdue column
    formatter(value, row, column, data, default_formatter) {

        value = default_formatter(
            value,
            row,
            column,
            data
        );

        if (
            column.fieldname === "days_overdue" &&
            data
        ) {

            const color = data.days_overdue >= 5
                ? "red"
                : "yellow";

            value = `
                <span class="indicator-pill ${color}">
                    ${value}
                </span>
            `;
        }

        return value;
    }
};
