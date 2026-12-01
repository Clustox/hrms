import frappe
from frappe.tests.utils import FrappeTestCase


def _co():
	return frappe.db.get_value("Company", {}, "name")


def _emp(first, reports_to=None):
	d = frappe.get_doc({"doctype": "Employee", "first_name": first, "company": _co(), "status": "Active",
		"date_of_joining": "2026-01-01", "gender": "Male", "date_of_birth": "1995-01-01"})
	if reports_to:
		d.reports_to = reports_to
	d.flags.ignore_mandatory = True
	d.insert(ignore_permissions=True)
	return d.name


def _leave(emp, frm, to, lt, status, days=1):
	d = frappe.get_doc({"doctype": "Leave Application", "employee": emp, "leave_type": lt,
		"from_date": frm, "to_date": to, "total_leave_days": days, "description": "test"})
	d.flags.ignore_validate = True
	d.flags.ignore_mandatory = True
	d.flags.ignore_permissions = True
	d.insert()
	frappe.db.set_value("Leave Application", d.name,
		{"status": status, "docstatus": 1 if status == "Approved" else 0}, update_modified=False)
	return d.name


class TestTeamLeaveExport(FrappeTestCase):
	def setUp(self):
		for lt in ("Annual Leave", "Casual Leave"):
			if not frappe.db.exists("Leave Type", lt):
				frappe.get_doc({"doctype": "Leave Type", "leave_type_name": lt}).insert(ignore_permissions=True)
		self.mgr = _emp("Mgr")
		self.rep = _emp("Rep", reports_to=self.mgr)
		self.other = _emp("Other")  # not a report of mgr
		_leave(self.rep, "2026-11-10", "2026-11-12", "Annual Leave", "Approved")  # in-month, approved -> included
		_leave(self.rep, "2026-10-05", "2026-10-06", "Casual Leave", "Approved")  # other month -> excluded
		_leave(self.rep, "2026-11-20", "2026-11-21", "Casual Leave", "Pending")   # not approved -> excluded
		_leave(self.other, "2026-11-15", "2026-11-16", "Annual Leave", "Approved")  # not a direct report -> excluded

	def test_direct_reports(self):
		from hrms.api import _direct_reports
		self.assertEqual(_direct_reports(self.mgr), [self.rep])
		self.assertEqual(_direct_reports(self.other), [])

	def test_team_approved_leaves_for_month(self):
		from hrms.api import _team_approved_leaves
		rows = _team_approved_leaves(self.mgr, "2026-11")
		self.assertEqual(len(rows), 1, rows)
		self.assertEqual(rows[0]["leave_type"], "Annual Leave")
		self.assertEqual(rows[0]["employee_name"], "Rep")
		self.assertEqual(str(rows[0]["from_date"]), "2026-11-10")

	def test_no_reports_returns_empty(self):
		from hrms.api import _team_approved_leaves
		self.assertEqual(_team_approved_leaves(self.other, "2026-11"), [])
