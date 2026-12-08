"""Live smoke-verify for hrms.team_reports.team_overview on a real site, run via
`bench execute hrms.tests._verify_team_overview.run`. Avoids the test-runner's
fixture bootstrap (which collides with existing dev data). Cleans up by identity.
NOT a replacement for hrms.tests.test_team_overview (CI, clean site); this just
proves the manager Reports overview end-to-end on the dev server: that it is
scoped to the caller's own direct reports and nobody else's.
"""

import frappe

MGR = "team.overview.verify.mgr@example.com"
REP = "team.overview.verify.rep@example.com"  # a direct report (also a non-manager)


def _emps():
	return frappe.get_all("Employee", filters={"employee_number": ["like", "TOV-VERIFY-%"]}, pluck="name")


def _cleanup():
	for name in _emps():
		frappe.db.delete("Attendance Request", {"employee": name})
	frappe.db.delete("Employee", {"employee_number": ["like", "TOV-VERIFY-%"]})
	for em in (MGR, REP):
		frappe.db.delete("User Permission", {"user": em})
		frappe.db.delete("User", {"name": em})
	frappe.db.commit()


def _user(email, fname):
	u = frappe.get_doc({"doctype": "User", "email": email, "first_name": fname,
	                    "send_welcome_email": 0, "user_type": "System User"})
	u.flags.no_welcome_mail = True
	u.insert(ignore_permissions=True)
	return u


def _employee(company, number, reports_to, user_id=None):
	return frappe.get_doc({
		"doctype": "Employee", "first_name": number, "last_name": "TOV",
		"company": company, "employee_number": number, "reports_to": reports_to,
		"status": "Active", "date_of_joining": "2026-01-01", "gender": "Male",
		"date_of_birth": "1995-01-01", "user_id": user_id,
	}).insert(ignore_permissions=True)


def run():
	from hrms.team_reports import team_overview

	_cleanup()
	results = []
	try:
		company = (frappe.db.get_single_value("Global Defaults", "default_company")
		           or frappe.get_all("Company", limit=1, pluck="name")[0])
		# An existing active employee to anchor the mandatory reports_to above our
		# own manager (so the "unrelated" employee reports elsewhere, not to us).
		top = frappe.get_all("Employee", filters={"status": "Active"}, limit=1, pluck="name")[0]

		mgr_user = _user(MGR, "TovMgr")
		rep_user = _user(REP, "TovRep")

		mgr = _employee(company, "TOV-VERIFY-MGR", top, user_id=MGR)
		rep_a = _employee(company, "TOV-VERIFY-A", mgr.name, user_id=REP)
		rep_b = _employee(company, "TOV-VERIFY-B", mgr.name)
		unrelated = _employee(company, "TOV-VERIFY-X", top)  # reports to `top`, not us

		# A pending WFH request for report A -> must surface in pending_aging.
		frappe.get_doc({
			"doctype": "Attendance Request", "employee": rep_a.name, "company": company,
			"from_date": "2026-12-02", "to_date": "2026-12-02", "reason": "Work From Home",
		}).insert(ignore_permissions=True)
		frappe.db.commit()

		# 1) manager overview is scoped to their own direct reports only
		frappe.set_user(MGR)
		res = team_overview("2026-01-01", "2026-12-31")
		frappe.set_user("Administrator")
		assert res["empty"] is False, res
		lu_names = {r["employee_name"] for r in res["leave_usage"]["rows"]}
		assert lu_names == {rep_a.employee_name, rep_b.employee_name}, lu_names
		exp_names = {r["employee_name"] for r in res["expense_summary"]}
		assert exp_names == {rep_a.employee_name, rep_b.employee_name}, exp_names
		assert unrelated.employee_name not in lu_names and unrelated.employee_name not in exp_names
		assert isinstance(res["attendance"], list), type(res["attendance"])
		results.append("PASS manager_overview_scoped_to_direct_reports")

		# 2) pending WFH request appears in aging, for report A, not the unrelated emp
		aging_emps = {p["employee_name"] for p in res["pending_aging"]}
		assert rep_a.employee_name in aging_emps, aging_emps
		assert unrelated.employee_name not in aging_emps, aging_emps
		wfh = [p for p in res["pending_aging"] if p["employee_name"] == rep_a.employee_name]
		assert wfh and wfh[0]["type"] == "Work from home", wfh
		assert wfh[0]["waiting_days"] >= 0, wfh
		results.append("PASS pending_wfh_request_surfaces_in_aging")

		# 3) a non-manager (report A has no reports) gets empty datasets
		frappe.set_user(REP)
		res2 = team_overview("2026-01-01", "2026-12-31")
		frappe.set_user("Administrator")
		assert res2["empty"] is True, res2
		assert res2["attendance"] == [] and res2["pending_aging"] == [], res2
		assert res2["leave_usage"]["rows"] == [], res2
		results.append("PASS non_manager_gets_empty")

		# 4) reversed date range is rejected
		frappe.set_user(MGR)
		threw = False
		try:
			team_overview("2026-12-31", "2026-01-01")
		except frappe.ValidationError:
			threw = True
		frappe.set_user("Administrator")
		assert threw, "reversed date range was not rejected"
		results.append("PASS rejects_reversed_date_range")

		print("\n".join(results))
		print("ALL_PASS 4/4")
	finally:
		frappe.set_user("Administrator")
		_cleanup()

