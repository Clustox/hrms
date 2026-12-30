# Copyright (c) 2026, Clustox and contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from hrms.ats.roles import RECRUITER, SYSTEM_MANAGER_LOOKUPS, SYSTEM_MANAGER_READ, apply_roles_and_permissions


def make_user(*roles):
	email = f"la.{frappe.generate_hash(length=8)}@example.com"
	return (
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": "La", "send_welcome_email": 0, "enabled": 1, "roles": [{"role": r} for r in roles]}
		)
		.insert(ignore_permissions=True)
		.name
	)


def make_employee(user):
	# some sites make "Reports To" mandatory
	reports_to = frappe.db.get_value("Employee", {"status": "Active", "user_id": ["is", "not set"]}, "name")
	return (
		frappe.get_doc(
			{
				"reports_to": reports_to,
				"doctype": "Employee",
				"first_name": "La",
				"gender": "Female",
				"date_of_birth": "1992-01-01",
				"date_of_joining": "2024-01-01",
				"company": frappe.db.get_value("Company", None, "name"),
				"status": "Active",
				"user_id": user,
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


class TestLookupAccess(IntegrationTestCase):
	def test_a_system_manager_only_user_can_load_the_lookup_lists(self):
		apply_roles_and_permissions(commit=False)
		user = make_user("System Manager")
		for doctype in SYSTEM_MANAGER_LOOKUPS:
			with self.subTest(doctype=doctype):
				self.assertTrue(frappe.has_permission(doctype, "read", user=user))
				self.assertTrue(frappe.has_permission(doctype, "select", user=user))

	def test_a_recruiter_can_load_the_templates_and_lookups_on_the_job_and_offer_forms(self):
		apply_roles_and_permissions(commit=False)
		user = make_user(RECRUITER)
		for doctype in ("Job Opening Template", "Job Offer Term Template", "Terms and Conditions", "Employment Type", "Branch"):
			with self.subTest(doctype=doctype):
				self.assertTrue(
					frappe.has_permission(doctype, "read", user=user) or frappe.has_permission(doctype, "select", user=user)
				)

	def test_a_system_manager_can_read_a_department_and_interview_feedback(self):
		apply_roles_and_permissions(commit=False)
		user = make_user("System Manager")
		for doctype in ("Department", *SYSTEM_MANAGER_READ):
			with self.subTest(doctype=doctype):
				self.assertTrue(frappe.has_permission(doctype, "read", user=user))
		self.assertFalse(frappe.has_permission("Interview Feedback", "write", user=user))

	def test_the_lookup_rule_does_not_give_write_access(self):
		apply_roles_and_permissions(commit=False)
		user = make_user("System Manager")
		for doctype in SYSTEM_MANAGER_LOOKUPS:
			with self.subTest(doctype=doctype):
				self.assertFalse(frappe.has_permission(doctype, "write", user=user))

	def test_the_applicant_source_name_ignores_the_employee_user_permission(self):
		from hrms.ats.setup import ensure_applicants_ignore_employee_permission

		ensure_applicants_ignore_employee_permission()
		frappe.clear_cache(doctype="Job Applicant")
		self.assertEqual(frappe.get_meta("Job Applicant").get_field("source_name").ignore_user_permissions, 1)

	def test_the_requested_by_field_ignores_the_employee_user_permission(self):
		self.assertEqual(frappe.get_meta("Job Requisition").get_field("requested_by").ignore_user_permissions, 1)

	def test_an_employee_user_permission_does_not_hide_requisitions_from_approvers(self):
		approver = make_user("System Manager")
		employee = make_employee(approver)
		# saving an Employee linked to a user creates this restriction by itself
		self.assertTrue(frappe.db.exists("User Permission", {"user": approver, "allow": "Employee", "for_value": employee}))
		requester = make_user("Requisition Requester")
		requester_employee = make_employee(requester)
		doc = frappe.get_doc(
			{
				"doctype": "Job Requisition",
				"designation": frappe.get_all("Designation", pluck="name", limit=1)[0],
				"no_of_positions": 1,
				"expected_compensation": 1,
				"company": frappe.db.get_value("Company", None, "name"),
				"requested_by": requester_employee,
				"posting_date": frappe.utils.today(),
				"description": "Test",
			}
		)
		doc.owner = requester
		doc.insert(ignore_permissions=True)
		frappe.db.set_value("Job Requisition", doc.name, "owner", requester)
		frappe.set_user(approver)
		try:
			self.assertIn(doc.name, frappe.get_list("Job Requisition", pluck="name"))
		finally:
			frappe.set_user("Administrator")
