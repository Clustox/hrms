import frappe
from frappe.tests.utils import FrappeTestCase


class TestSaveProfileFields(FrappeTestCase):
	"""Covers hrms.api.save_profile_fields: the owner-only self-service save
	that lets an APPROVED employee edit a restricted subset of their own
	Employee record (contact, emergency, a short personal set, and the
	Education / External Work History child tables), regardless of onboarding
	status. Mirrors the owner-write + commit-cleanup pattern of
	hrms.tests.test_onboarding.TestSaveOnboardingFields.
	"""

	FIELD = "current_address"  # sits at Employee permlevel 1 (ESS read-only)

	def setUp(self):
		# Targeted permlevel-1 setup for one field (same approach as
		# TestSaveOnboardingFields.setUp -- the full apply_field_levels helper
		# references roles this test site may not have).
		self._permlevel_ps = frappe.get_all(
			"Property Setter",
			filters={"doc_type": "Employee", "field_name": self.FIELD, "property": "permlevel"},
			pluck="name",
		)
		for ps in self._permlevel_ps:
			frappe.delete_doc("Property Setter", ps, force=True, ignore_permissions=True)
		frappe.make_property_setter({
			"doctype": "Employee", "doctype_or_field": "DocField", "fieldname": self.FIELD,
			"property": "permlevel", "value": 1, "property_type": "Int",
		})
		frappe.clear_cache(doctype="Employee")

		self.email = "ess.profile.save@example.com"
		# save_profile_fields commits, defeating per-test rollback -- clear any
		# leftovers from a prior run by identity.
		frappe.db.delete("Employee", {"user_id": self.email})
		frappe.db.delete("User", {"name": self.email})
		frappe.db.commit()

		user = frappe.get_doc({
			"doctype": "User", "email": self.email, "first_name": "Ess", "last_name": "Profile",
			"send_welcome_email": 0, "user_type": "System User",
		})
		user.flags.no_welcome_mail = True
		user.insert(ignore_permissions=True)

		# Link Employee.user_id BEFORE adding the ESS role (erpnext's
		# validate_employee_role strips the role from an unlinked user). This
		# employee is APPROVED -- past onboarding -- unlike the onboarding tests.
		self.emp = frappe.get_doc({
			"doctype": "Employee", "first_name": "Ess", "last_name": "Profile",
			"company": "Clustox", "status": "Active", "date_of_joining": "2026-01-01",
			"gender": "Male", "date_of_birth": "1995-01-01",
			"custom_onboarding_status": "Approved",
			"user_id": self.email,
		}).insert(ignore_permissions=True)

		user.reload()
		user.add_roles("Employee Self Service")
		self.assertIn("Employee Self Service", frappe.get_roles(self.email))

		if not frappe.db.exists("User Permission",
		                        {"user": self.email, "allow": "Employee", "for_value": self.emp.name}):
			frappe.get_doc({
				"doctype": "User Permission", "user": self.email, "allow": "Employee",
				"for_value": self.emp.name, "apply_to_all_doctypes": 1,
			}).insert(ignore_permissions=True)

	def tearDown(self):
		frappe.set_user("Administrator")
		for ps in frappe.get_all(
			"Property Setter",
			filters={"doc_type": "Employee", "field_name": self.FIELD, "property": "permlevel"},
			pluck="name",
		):
			frappe.delete_doc("Property Setter", ps, force=True, ignore_permissions=True)
		frappe.clear_cache(doctype="Employee")
		frappe.db.delete("User Permission", {"user": self.email})
		frappe.db.delete("Employee", {"user_id": self.email})
		frappe.db.delete("User", {"name": self.email})
		frappe.db.commit()

	def test_owner_saves_contact_and_child_tables_persist(self):
		from hrms.api import save_profile_fields

		frappe.set_user(self.email)
		res = save_profile_fields({
			"cell_number": "03009998877",
			"person_to_be_contacted": "Jane Doe",
			"emergency_phone_number": "03001112222",
			"relation": "Spouse",
			"education": [
				{"qualification": "BS Computer Science", "level": "Graduate",
				 "school_univ": "FAST NUCES", "year_of_passing": 2016},
			],
			"external_work_history": [
				{"company_name": "Acme Corp", "designation": "Engineer", "total_experience": "3 years"},
			],
		})
		frappe.set_user("Administrator")

		self.assertTrue(res["ok"])
		self.assertEqual(res["employee"], self.emp.name)
		self.assertEqual(frappe.db.get_value("Employee", self.emp.name, "cell_number"), "03009998877")
		self.assertEqual(frappe.db.get_value("Employee", self.emp.name, "person_to_be_contacted"), "Jane Doe")

		emp = frappe.get_doc("Employee", self.emp.name)
		self.assertEqual(len(emp.education), 1)
		self.assertEqual(emp.education[0].qualification, "BS Computer Science")
		self.assertEqual(emp.education[0].school_univ, "FAST NUCES")
		self.assertEqual(len(emp.external_work_history), 1)
		self.assertEqual(emp.external_work_history[0].company_name, "Acme Corp")

	def test_bypasses_permlevel_1_field(self):
		from hrms.api import save_profile_fields

		# Direct ESS write to a permlevel-1 field silently no-ops (Frappe resets it).
		frappe.set_user(self.email)
		frappe.client.set_value("Employee", self.emp.name, self.FIELD, "Direct-Write-Blocked")
		frappe.set_user("Administrator")
		self.assertFalse(frappe.db.get_value("Employee", self.emp.name, self.FIELD))

		# The whitelisted self-service save persists it even though status is Approved.
		frappe.set_user(self.email)
		save_profile_fields({self.FIELD: "123 Main Street"})
		frappe.set_user("Administrator")
		self.assertEqual(frappe.db.get_value("Employee", self.emp.name, self.FIELD), "123 Main Street")

	def test_rejects_non_whitelisted_field(self):
		from hrms.api import save_profile_fields

		frappe.set_user(self.email)
		# department is HR-owned -- must be refused, not silently dropped.
		with self.assertRaises(frappe.ValidationError):
			save_profile_fields({"department": "Engineering", "cell_number": "0300"})
		frappe.set_user("Administrator")
		# and the whole call is rejected -- the valid field alongside it did NOT save.
		self.assertNotEqual(frappe.db.get_value("Employee", self.emp.name, "cell_number"), "0300")

	def test_rejects_caller_with_no_employee(self):
		from hrms.api import save_profile_fields

		other_email = "ess.profile.noemp@example.com"
		frappe.db.delete("User", {"name": other_email})
		other = frappe.get_doc({
			"doctype": "User", "email": other_email, "first_name": "No", "last_name": "Emp",
			"send_welcome_email": 0, "user_type": "System User",
		})
		other.flags.no_welcome_mail = True
		other.insert(ignore_permissions=True)
		self.addCleanup(lambda: frappe.delete_doc("User", other_email, force=True, ignore_permissions=True))

		frappe.set_user(other_email)
		with self.assertRaises(frappe.PermissionError):
			save_profile_fields({"cell_number": "0300"})
		frappe.set_user("Administrator")
