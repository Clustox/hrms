# Copyright (c) 2026, Clustox and contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today

REQUESTER = "Requisition Requester"


def make_requester() -> str:
	email = f"requester.{frappe.generate_hash(length=6)}@example.com"
	user = frappe.get_doc(
		{"doctype": "User", "email": email, "first_name": "Requester", "send_welcome_email": 0, "user_type": "System User"}
	).insert(ignore_permissions=True)
	user.add_roles(REQUESTER)
	return email


def make_requisition(owner: str, **values):
	employee = frappe.get_all("Employee", filters={"status": "Active"}, fields=["name", "company", "department", "designation"], limit=1)[0]
	doc = frappe.get_doc(
		{
			"doctype": "Job Requisition",
			"designation": employee.designation or frappe.get_all("Designation", pluck="name", limit=1)[0],
			"department": employee.department,
			"company": employee.company,
			"requested_by": employee.name,
			"no_of_positions": 1,
			"expected_compensation": 100000,
			"posting_date": today(),
			"expected_by": add_days(today(), 14),
			"description": "Test",
			"reason_for_requesting": "Test",
		}
	).insert(ignore_permissions=True)
	for field, value in {"owner": owner, **values}.items():
		doc.db_set(field, value, update_modified=False)
	return doc.name


def read_as(user: str, name: str):
	frappe.set_user(user)
	try:
		doc = frappe.get_doc("Job Requisition", name)
		doc.check_permission("read")
		doc.apply_fieldlevel_read_permissions()
		return doc
	finally:
		frappe.set_user("Administrator")


class TestRequesterSeesTheDecision(IntegrationTestCase):
	def test_the_requester_sees_why_a_request_was_rejected(self):
		user = make_requester()
		name = make_requisition(user, status="Rejected", rejection_reason="Budget is frozen this quarter")
		self.assertEqual(read_as(user, name).get("rejection_reason"), "Budget is frozen this quarter")

	def test_the_requester_sees_why_a_request_was_put_on_hold(self):
		user = make_requester()
		name = make_requisition(user, status="On Hold", hold_reason="Waiting for the new budget")
		self.assertEqual(read_as(user, name).get("hold_reason"), "Waiting for the new budget")

	def test_the_requester_never_sees_the_approved_salary_range(self):
		user = make_requester()
		name = make_requisition(user, status="Open & Approved", approved_salary_lower=150000, approved_salary_upper=170000)
		doc = read_as(user, name)
		self.assertFalse(doc.get("approved_salary_lower"))
		self.assertFalse(doc.get("approved_salary_upper"))

	def test_hr_sees_the_approved_salary_range(self):
		name = make_requisition("Administrator", status="Open & Approved", approved_salary_lower=150000, approved_salary_upper=170000)
		doc = frappe.get_doc("Job Requisition", name)
		self.assertEqual((doc.approved_salary_lower, doc.approved_salary_upper), (150000, 170000))

	def test_a_requester_cannot_open_someone_elses_request(self):
		mine, other = make_requester(), make_requester()
		name = make_requisition(other, status="Rejected", rejection_reason="Not mine")
		with self.assertRaises(frappe.PermissionError):
			read_as(mine, name)
