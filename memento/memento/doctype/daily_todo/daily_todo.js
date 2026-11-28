// Copyright (c) 2026, Sagar Patil and contributors
// For license information, please see license.txt

frappe.ui.form.on("Daily ToDo", {
    setup(frm){
        $("span.sidebar-toggle-btn").hide();
		$(".col-lg-2.layout-side-section").hide();
    },
	refresh(frm) {
        frm.get_field("todo")?.$wrapper.find(".clearfix").remove();
	},
});
