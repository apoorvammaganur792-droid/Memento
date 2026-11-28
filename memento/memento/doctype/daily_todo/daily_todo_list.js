frappe.listview_settings["Daily ToDo"] = {
	refresh: function (listview) {
		// frm.trigger("onload_post_render");
		$("span.sidebar-toggle-btn").hide();
		$(".col-lg-2.layout-side-section").hide();
	},
};
