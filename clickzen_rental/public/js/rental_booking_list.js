frappe.listview_settings["Rental Booking"] = {
  onload(listview) {
    listview.page.add_inner_button("Scan Booking", () =>
      new frappe.ui.Scanner({
        dialog: true,
        multiple: false,
        on_scan(data) {
          const code = (data.result && data.result.text) || data.decodedText;
          frappe.set_route("Form", "Rental Booking", decodeURIComponent(code.split("/").pop()));
        },
      })
    );
  },
};