"""The Jobs list: a Salary column that says "Negotiable" when no salary is defined, and a Board view.

The list shows position, department, location, headcount (positions - hired), owner, salary and
status. Salary is stored as text on the job so the list never works it out per row.
"""

import frappe
from frappe.utils import fmt_money

BOARD_NAME = "Jobs"
NEGOTIABLE = "Negotiable"
CARD_FIELDS = ["department", "location", "headcount", "salary_display"]


def salary_text(lower, upper, currency=None, negotiable=False) -> str:
	"""'Negotiable' when the flag is set or no salary is defined, otherwise the range."""
	lower, upper = lower or 0, upper or 0
	if negotiable or not (lower or upper):
		return NEGOTIABLE
	plain = lambda v: f"{v:,.0f}"  # noqa: E731
	prefix = fmt_money(0, 0, currency).replace("0", "").strip() if currency else ""
	label = lambda v: f"{prefix} {plain(v)}".strip()  # noqa: E731
	if lower and upper:
		return f"{label(lower)} - {plain(upper)}"
	return f"From {label(lower)}" if lower else f"Up to {label(upper)}"


def is_negotiable(doc) -> bool:
	return bool(doc.get("salary_negotiable")) or not (doc.get("lower_range") or doc.get("upper_range"))


def set_salary_display(doc, method=None):
	"""Job Opening validate: no salary defined means Negotiable, and the checkbox follows."""
	if not (doc.get("lower_range") or doc.get("upper_range")):
		doc.salary_negotiable = 1
	doc.salary_display = salary_text(
		doc.get("lower_range"), doc.get("upper_range"), doc.get("currency"), doc.get("salary_negotiable")
	)


def backfill_salary_display(commit: bool = True) -> int:
	"""after_migrate: fill the Salary column for jobs saved before it existed."""
	rows = frappe.get_all(
		"Job Opening",
		fields=["name", "lower_range", "upper_range", "currency", "salary_negotiable", "salary_display"],
	)
	changed = 0
	for r in rows:
		negotiable = 1 if not (r.lower_range or r.upper_range) else r.salary_negotiable
		text = salary_text(r.lower_range, r.upper_range, r.currency, negotiable)
		if text != r.salary_display or negotiable != r.salary_negotiable:
			frappe.db.set_value(
				"Job Opening", r.name, {"salary_display": text, "salary_negotiable": negotiable}, update_modified=False
			)
			changed += 1
	if commit:
		frappe.db.commit()
	return changed


def ensure_jobs_board(commit: bool = True) -> None:
	"""after_migrate: a Kanban board of jobs by status, so the list has a Board view."""
	import json

	if frappe.db.exists("Kanban Board", BOARD_NAME):
		frappe.db.set_value("Kanban Board", BOARD_NAME, "fields", json.dumps(CARD_FIELDS))
		return
	board = frappe.new_doc("Kanban Board")
	board.fields = json.dumps(CARD_FIELDS)
	board.kanban_board_name = BOARD_NAME
	board.reference_doctype = "Job Opening"
	board.field_name = "status"
	board.private = 0
	board.show_labels = 1
	for status in ("Open", "Closed"):
		board.append("columns", {"column_name": status, "status": "Active"})
	board.insert(ignore_permissions=True)
	if commit:
		frappe.db.commit()
