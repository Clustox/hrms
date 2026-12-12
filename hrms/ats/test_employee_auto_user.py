# Copyright (c) 2026, Clustox and contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from hrms.ats.test_interviewer_access import make_user


class TestEmployeeAutoUser(IntegrationTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def new_employee(self, user, **values):
		reports_to = frappe.db.get_value("Employee", {"status": "Active", "user_id": ["is", "not set"]}, "name")
		frappe.set_user(user)
		return frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": "Auto",
				"last_name": frappe.generate_hash(length=6),
				"gender": "Female",
				"date_of_birth": "1993-01-01",
				"date_of_joining": "2026-01-01",
				"company": frappe.db.get_value("Company", None, "name"),
				"status": "Active",
				"reports_to": reports_to,
				**values,
			}
		).insert()

	def test_hr_saves_an_employee_with_create_user_automatically(self):
		hr = make_user("HR User")
		email = f"auto.{frappe.generate_hash(length=6)}@example.com"
		employee = self.new_employee(hr, company_email=email, create_user_automatically=1, create_user_permission=0)
		frappe.set_user("Administrator")
		employee.reload()
		self.assertEqual(employee.user_id, email)
		self.assertTrue(frappe.db.exists("User", email))
		roles = set(frappe.get_roles(email))
		self.assertIn("Employee", roles)
		self.assertNotIn("System Manager", roles)
		self.assertNotIn("HR Manager", roles)  # HR cannot hand out roles through this

	def test_hr_can_also_restrict_the_new_user_to_their_own_record(self):
		hr = make_user("HR User")
		email = f"restricted.{frappe.generate_hash(length=6)}@example.com"
		employee = self.new_employee(hr, company_email=email, create_user_automatically=1, create_user_permission=1)
		frappe.set_user("Administrator")
		self.assertTrue(frappe.db.exists("User Permission", {"user": email, "allow": "Employee", "for_value": employee.name}))
		self.assertTrue(frappe.db.exists("User Permission", {"user": email, "allow": "Company", "for_value": employee.company}))

	def test_no_user_is_made_unless_asked(self):
		hr = make_user("HR User")
		employee = self.new_employee(hr, company_email=f"none.{frappe.generate_hash(length=6)}@example.com", create_user_automatically=0)
		frappe.set_user("Administrator")
		self.assertFalse(frappe.db.get_value("Employee", employee.name, "user_id"))

	def test_someone_without_an_hr_role_cannot_use_it_to_make_a_user(self):
		outsider = make_user("Employee")
		with self.assertRaises(frappe.PermissionError):
			self.new_employee(outsider, company_email=f"x.{frappe.generate_hash(length=6)}@example.com", create_user_automatically=1)
