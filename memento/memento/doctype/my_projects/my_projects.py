# Copyright (c) 2026, Sagar Patil and contributors
# For license information, please see license.txt

# import frappe
import frappe
from frappe.model.document import Document
from frappe.utils import now_datetime, time_diff_in_seconds


class MyProjects(Document):

    def validate(self):

        previous = self.get_doc_before_save()

        previous_status = previous.status if previous else None

        # Automatically record project start time
        if self.status == "In Progress" and not self.project_start_time:
            self.project_start_time = now_datetime()

        # Calculate duration when project is completed
        if self.status == "Completed":

            if not self.project_start_time:
                frappe.throw("Please set Project Start Time before completing the project.")

            # Set end time only when completing for the first time
            if previous_status != "Completed" or not self.project_end_time:
                self.project_end_time = now_datetime()

            # Calculate total duration in seconds
            duration = time_diff_in_seconds(
                self.project_end_time,
                self.project_start_time
            )

            self.total_duration = max(0, int(duration))

        # Reset completion details if project is reopened
        elif previous_status == "Completed":

            self.project_end_time = None
            self.total_duration = 0