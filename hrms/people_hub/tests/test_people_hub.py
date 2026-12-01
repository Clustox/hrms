import frappe
from frappe.tests.utils import FrappeTestCase

CONTENT_DOCTYPES = ["People Hub Policy", "People Hub Process", "People Hub Contact", "People Hub Photo"]
ALL_DOCTYPES = ["People Hub Settings", *CONTENT_DOCTYPES, "People Hub Process Link"]


class TestPeopleHubModel(FrappeTestCase):
	def test_all_doctypes_exist(self):
		for dt in ALL_DOCTYPES:
			self.assertTrue(frappe.db.exists("DocType", dt), dt)

	def test_employee_and_ess_have_read_each_content_doctype(self):
		for dt in CONTENT_DOCTYPES:
			for role in ["Employee", "Employee Self Service"]:
				perms = frappe.get_all("DocPerm",
					filters={"parent": dt, "role": role, "permlevel": 0}, fields=["read"])
				self.assertTrue(perms and perms[0].read, f"{role} read on {dt}")

	def test_only_hr_can_write_policy(self):
		for role, can in [("HR Manager", 1), ("HR User", 1), ("Employee", 0)]:
			perms = frappe.get_all("DocPerm",
				filters={"parent": "People Hub Policy", "role": role, "permlevel": 0},
				fields=["write"])
			got = perms[0].write if perms else 0
			self.assertEqual(int(got or 0), can, f"{role} write on Policy")
