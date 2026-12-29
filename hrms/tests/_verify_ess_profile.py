"""Live smoke-verify for hrms.api.save_profile_fields on a real site, run via
`bench execute hrms.tests._verify_ess_profile.run`. Avoids the test-runner's
fixture bootstrap (which collides with existing dev data). Cleans up by
identity. NOT a replacement for hrms.tests.test_ess_profile (CI, clean site);
this just proves the endpoint end-to-end on the dev server.
"""

import frappe

EMAIL = "ess.profile.verify@example.com"
NOEMP = "ess.profile.verify.noemp@example.com"


def _cleanup():
	for em in (EMAIL, NOEMP):
		frappe.db.delete("User Permission", {"user": em})
		frappe.db.delete("Employee", {"user_id": em})
		frappe.db.delete("User", {"name": em})
	frappe.db.commit()


def _setup_owner():
	user = frappe.get_doc({
		"doctype": "User", "email": EMAIL, "first_name": "EssVerify",
		"send_welcome_email": 0, "user_type": "System User",
	})
	user.flags.no_welcome_mail = True
	user.insert(ignore_permissions=True)
	company = (frappe.db.get_single_value("Global Defaults", "default_company")
	           or frappe.get_all("Company", limit=1, pluck="name")[0])
	# This site makes employee_number + reports_to mandatory on Employee.
	manager = frappe.get_all("Employee", filters={"status": "Active"}, limit=1, pluck="name")[0]
	emp = frappe.get_doc({
		"doctype": "Employee", "first_name": "EssVerify", "last_name": "Owner",
		"company": company, "employee_number": "ESS-VERIFY-1", "reports_to": manager,
		"status": "Active", "date_of_joining": "2026-01-01", "gender": "Male",
		"date_of_birth": "1995-01-01", "custom_onboarding_status": "Approved",
		"user_id": EMAIL,
	}).insert(ignore_permissions=True)
	user.reload()
	user.add_roles("Employee Self Service")
	if not frappe.db.exists("User Permission", {"user": EMAIL, "allow": "Employee", "for_value": emp.name}):
		frappe.get_doc({
			"doctype": "User Permission", "user": EMAIL, "allow": "Employee",
			"for_value": emp.name, "apply_to_all_doctypes": 1,
		}).insert(ignore_permissions=True)
	frappe.db.commit()
	return emp.name


def run():
	from hrms.api import save_profile_fields

	_cleanup()
	results = []
	try:
		emp_name = _setup_owner()

		# 1) owner saves contact + child tables -> persist
		frappe.set_user(EMAIL)
		res = save_profile_fields({
			"cell_number": "03009998877",
			"person_to_be_contacted": "Jane Doe",
			"emergency_phone_number": "03001112222",
			"relation": "Spouse",
			"education": [{"qualification": "BS Computer Science", "level": "Graduate",
			               "school_univ": "FAST NUCES", "year_of_passing": 2016}],
			"external_work_history": [{"company_name": "Acme Corp", "designation": "Engineer",
			                           "total_experience": "3 years"}],
		})
		frappe.set_user("Administrator")
		assert res["ok"] and res["employee"] == emp_name, res
		emp = frappe.get_doc("Employee", emp_name)
		assert emp.cell_number == "03009998877", emp.cell_number
		assert emp.person_to_be_contacted == "Jane Doe"
		assert len(emp.education) == 1 and emp.education[0].qualification == "BS Computer Science"
		assert len(emp.external_work_history) == 1 and emp.external_work_history[0].company_name == "Acme Corp"
		results.append("PASS owner_saves_contact_and_child_tables_persist")

		# 2) edit replaces child rows (add/remove works)
		frappe.set_user(EMAIL)
		save_profile_fields({"education": [
			{"qualification": "MS Data Science", "school_univ": "LUMS", "year_of_passing": 2019},
			{"qualification": "BS CS", "school_univ": "FAST", "year_of_passing": 2016},
		]})
		frappe.set_user("Administrator")
		emp = frappe.get_doc("Employee", emp_name)
		assert len(emp.education) == 2, len(emp.education)
		results.append("PASS education_rows_replaced")

		# 3) non-whitelisted field rejected (and valid sibling not saved)
		frappe.set_user(EMAIL)
		threw = False
		try:
			save_profile_fields({"department": "Engineering", "cell_number": "0300"})
		except frappe.ValidationError:
			threw = True
		frappe.set_user("Administrator")
		assert threw, "non-whitelisted field was not rejected"
		assert frappe.db.get_value("Employee", emp_name, "cell_number") == "03009998877"
		results.append("PASS rejects_non_whitelisted_field")

		# 4) caller with no Employee rejected
		other = frappe.get_doc({"doctype": "User", "email": NOEMP, "first_name": "NoEmp",
		                        "send_welcome_email": 0, "user_type": "System User"})
		other.flags.no_welcome_mail = True
		other.insert(ignore_permissions=True)
		frappe.db.commit()
		frappe.set_user(NOEMP)
		threw = False
		try:
			save_profile_fields({"cell_number": "0300"})
		except frappe.PermissionError:
			threw = True
		frappe.set_user("Administrator")
		assert threw, "caller with no employee was not rejected"
		results.append("PASS rejects_caller_with_no_employee")

		print("\n".join(results))
		print("ALL_PASS 4/4")
	finally:
		frappe.set_user("Administrator")
		_cleanup()
