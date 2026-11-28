
import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime


@frappe.whitelist()
def get_my_todos(task_id):
    """Fetch only the current user's personal tasks."""
    user = frappe.session.user
    if user == "Guest":
        frappe.throw(_("Please log in first."))

    todos = frappe.get_list(
        "ToDo Table",
        filters={
            "parent": task_id,
            "parenttype": "Tasks",
            # Add any extra child-level filters here, e.g.:
        },
        fields=["*"],
        order_by="idx asc",          # Keeps the exact row order shown in the UI table
        ignore_permissions=True      # Required when querying child tables via get_list
    )
    # todos = frappe.get_list("ToDo Table",filters={"allocated_to": user},fields=["name", "todo","status","start_on","end_on","total_duration","allocated_by","all"],order_by="creation asc",page_length=limit)
    return todos

@frappe.whitelist()
def create_todo(todo,task_id):
    """Create a personal task for the logged-in user."""

    user = frappe.session.user

    if user == "Guest":
        frappe.throw(_("Please log in first."))

    todo = (todo or "").strip()

    if not todo:
        frappe.throw(_("Task todo is required."))

    if len(todo) > 5000:
        frappe.throw(_("Task todo cannot exceed 5000 characters."))


    task_doc = frappe.get_doc("Tasks", task_id)

    # 2. Append a new row using the parent's table fieldname (replace 'todo_table' with your actual fieldname)
    task_doc.append("task_todo", {
        "todo": todo,
        "start_on": now_datetime(),
        "allocated_to": frappe.session.user,
        "status": 0
    })

    # 3. Save the parent document (this automatically saves the child row and sets parent/parenttype/idx)
    task_doc.save(ignore_permissions=True)

    return {
        "name": "todo.name",
        "message": _("Task created successfully.")
    }


# @frappe.whitelist()
# def update_todo_status(name, status):
#     """Complete or reopen an owned personal task."""
#     user = frappe.session.user
#     if user == "Guest":
#         frappe.throw(_("Please log in first."))


#     # if status == "1":
#     #     frappe.msgprint(_("Completing task: {0}").format(name))
#     # elif status == "0":
#     #     frappe.msgprint(_("Reopening task: {0}").format(name))

#     # else:
#     #     frappe.msgprint(_("Invalid status value: {0}").format(status))
#     # return
#     # frappe.msgprint(str(status))

#     if status not in ["1", "0"]:
#         frappe.throw(_("Invalid task status."))

#     todo = frappe.get_doc("Daily ToDo", name)

#     # Prevent modifying another user's task.
#     if todo.allocated_to != user:
#         frappe.throw(
#             _("You are not authorized to update this task."),
#             frappe.PermissionError
#         )

#     if todo.status == "Cancelled":
#         frappe.throw(_("Cancelled tasks cannot be updated."))

#     todo.status = status
#     todo.save()

#     return {
#         "name": todo.name,
#         "status": todo.status,
#         "message": _("Task updated successfully.")
#     }

@frappe.whitelist()
def update_todo(task_id,name, todo):
    # frappe.msgprint(f"Updating description for task: {name} to: {description}")
    """Update an existing personal task."""

    user = frappe.session.user

    if user == "Guest":
        frappe.throw(_("Please log in first."))

    todo = (todo or "").strip()

    if not todo:
        frappe.throw(_("Task todo cannot be empty."))

    if len(todo) > 5000:
        frappe.throw(_("Task todo cannot exceed 5000 characters."))

    # todo = frappe.get_doc("Daily ToDo", name)

    task_doc = frappe.get_doc("Tasks",task_id)

    todo_updated = None

    for row in task_doc.todo_table:
        if row.allocated_to != user:
            frappe.throw(
                _("You are not authorized to edit this task."),
                frappe.PermissionError
            )
            return

        if row.name == name:
            row.todo = todo
            row.save(ignore_permissions=True)

            todo_updated = row
    return {
        "name": todo_updated.name,
        "todo": todo_updated.todo,
        "modified": todo_updated.modified,
        "message": _("Task updated successfully.")
    }

# @frappe.whitelist()
# def update_todo(name, todo):
#     """Update an existing personal task without modifying the parent Tasks doc."""
#     user = frappe.session.user
#     if user == "Guest":
#         frappe.throw(_("Please log in first."))

#     todo = (todo or "").strip()
#     if not todo:
#         frappe.throw(_("Task todo cannot be empty."))

#     if len(todo) > 5000:
#         frappe.throw(_("Task todo cannot exceed 5000 characters."))

#     # 1. Check existence and ownership in one lightweight query
#     allocated_to = frappe.db.get_value("ToDo Table", name, "allocated_to")
#     if not allocated_to:
#         frappe.throw(_("Task item not found."), frappe.DoesNotExistError)

#     if allocated_to != user:
#         frappe.throw(
#             _("You are not authorized to edit this task."),
#             frappe.PermissionError
#         )

#     # 2. Update ONLY the child row (automatically updates child's 'modified' & 'modified_by')
#     frappe.db.set_value("ToDo Table", name, "todo", todo)

#     modified = frappe.db.get_value("ToDo Table", name, "modified")

#     return {
#         "name": name,
#         "todo": todo,
#         "modified": modified,
#         "message": _("Task updated successfully.")
#     }


@frappe.whitelist()
def update_todo(name, todo_text=None, status=None):
    """Update an owned personal task row inside the parent Tasks document."""
    user = frappe.session.user
    if user == "Guest":
        frappe.throw(_("Please log in first."))

    if not frappe.db.exists("ToDo Table", name):
        frappe.throw(_("Task item not found."), frappe.DoesNotExistError)

    # Fetch ownership and parent link metadata
    todo_meta = frappe.db.get_value(
        "ToDo Table",
        name,
        ["allocated_to", "parent", "parenttype", "parentfield"],
        as_dict=True
    )

    if todo_meta.allocated_to != user:
        frappe.throw(
            _("You are not authorized to update this task."),
            frappe.PermissionError
        )

    # Load the parent document
    parent_doc = frappe.get_doc(todo_meta.parenttype, todo_meta.parent)

    # Find and update the matching child row
    updated_row = None
    for row in parent_doc.get(todo_meta.parentfield) or []:
        if row.name == name:
            if todo_text is not None:
                row.todo = todo_text
            if status is not None:
                row.status = frappe.utils.cint(status)
            updated_row = row
            break

    if not updated_row:
        frappe.throw(_("Task item not found on parent document."))

    # Save parent document so parent validations and modified timestamp update
    parent_doc.save(ignore_permissions=True)

    return {
        "message": _("Task updated successfully."),
        "data": updated_row.as_dict()
    }





# @frappe.whitelist()
# def delete_my_todo(name):
#     """Delete an owned personal task."""
#     user = frappe.session.user
#     if user == "Guest":
#         frappe.throw(_("Please log in first."))

#     todo = frappe.get_doc("ToDo Table", name)
#     if todo.allocated_to != user:
#         frappe.throw(
#             _("You are not authorized to delete this task."),
#             frappe.PermissionError
#         )

#     frappe.delete_doc(
#         "ToDo Table",
#         name,
#         ignore_permissions=True
#     )

#     return {
#         "message": _("Task deleted successfully.")
#     }


@frappe.whitelist()
def delete_my_todo(name):
    """Delete an owned personal task from the parent Tasks document."""
    user = frappe.session.user
    if user == "Guest":
        frappe.throw(_("Please log in first."))

    if not frappe.db.exists("ToDo Table", name):
        frappe.throw(_("Task item not found."), frappe.DoesNotExistError)

    # Fetch only the fields needed for validation and parent lookup
    todo = frappe.db.get_value(
        "ToDo Table",
        name,
        ["allocated_to", "parent", "parenttype", "parentfield"],
        as_dict=True
    )

    if todo.allocated_to != user:
        frappe.throw(
            _("You are not authorized to delete this task."),
            frappe.PermissionError
        )

    # Load the parent document
    parent_doc = frappe.get_doc(todo.parenttype, todo.parent)

    # Remove the matching row from the parent's child table list
    table_rows = parent_doc.get(todo.parentfield) or []
    parent_doc.set(
        todo.parentfield,
        [row for row in table_rows if row.name != name]
    )

    # Save parent: re-indexes 'idx', updates parent timestamp, and runs parent hooks
    parent_doc.save(ignore_permissions=True)

    return {
        "message": _("Task deleted successfully.")
    }