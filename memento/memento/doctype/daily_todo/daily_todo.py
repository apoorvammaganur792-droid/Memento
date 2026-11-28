# Copyright (c) 2026, Sagar Patil and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime,get_datetime
from frappe import _

class DailyToDo(Document):
	def before_insert(self):
		current_user = frappe.session.user
		# Detect if request came from a custom frappe.call endpoint (not Desk form savedocs)
		is_page_api_call = (
			getattr(frappe, "request", None) is not None
			and frappe.form_dict.get("cmd") != "frappe.desk.form.save.savedocs"
		)

		if is_page_api_call:
			# Personal ToDo created from your Page
			if not self.allocated_by:
				self.allocated_by = current_user
			if not self.allocated_to:
				self.allocated_to = current_user
		else:
			# Manual creation in Desk: assigner is current user, assignee is chosen in allocated_to
			self.allocated_by = current_user
			if not self.allocated_to:
				frappe.throw(_("Please select who this ToDo is allocated to."))


		if not self.start_on:
			self.start_on = now_datetime()

	def on_update(self):
		if self.status == 1 and not self.end_on:
			end_time = now_datetime()
			duration = (get_datetime(end_time) - get_datetime(self.start_on)).total_seconds() / 3600  # Calculate duration in hours
			if not self.end_on:
				self.db_set("end_on",end_time)

			if not self.total_duration:
				self.db_set("total_duration", round(duration, 2))

		elif self.status != 1 and self.end_on:
			self.db_set("end_on", None)
			self.db_set("total_duration", 0)