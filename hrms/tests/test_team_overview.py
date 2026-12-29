import frappe
from frappe.tests.utils import FrappeTestCase


class TestTeamOverview(FrappeTestCase):
	"""Covers hrms.team_reports.team_overview: the single date-range overview that
	powers the manager Reports page in /hrms_next. The security-relevant guarantee
	is SCOPE -- a manager sees their own direct reports and nobody else's -- plus
	the empty/non-manager and date-validation contract. team_overview is read-only
	(no commit), so the framework's per-test rollback cleans up the fixtures.

	Verified end-to-end on the dev server via
	hrms.tests._verify_team_overview.run (4/4).
	"""

	COMPANY = "Clustox"
	MGR_EMAIL = "team.overview.test.mgr@example.com"
	REP_EMAIL = "team.overview.test.rep@example.com"

	def _user(self, email, fname):
		u = frappe.get_doc({
			"doctype": "User", "email": email, "first_name": fname,
			"send_welcome_email": 0, "user_type": "System User",
		})
		u.flags.no_welcome_mail = True
		return u.insert(ignore_permissions=True)

	def _employee(self, number, reports_to=None, user_id=None):
		return frappe.get_doc({
			"doctype": "Employee", "first_name": number, "last_name": "TOV",
			"company": self.COMPANY, "employee_number": number, "reports_to": reports_to,
			"status": "Active", "date_of_joining": "2026-01-01", "gender": "Male",
			"date_of_birth": "1995-01-01", "user_id": user_id,
		}).insert(ignore_permissions=True)

	def setUp(self):
		self._user(self.MGR_EMAIL, "TovMgr")
		self._user(self.REP_EMAIL, "TovRep")
		self.mgr = self._employee("TOV-TEST-MGR", user_id=self.MGR_EMAIL)
		self.mgr2 = self._employee("TOV-TEST-MGR2")  # the "elsewhere" manager
		self.rep_a = self._employee("TOV-TEST-A", reports_to=self.mgr.name, user_id=self.REP_EMAIL)
		self.rep_b = self._employee("TOV-TEST-B", reports_to=self.mgr.name)
		self.unrelated = self._employee("TOV-TEST-X", reports_to=self.mgr2.name)

		# A pending WFH request for report A -> must surface in pending_aging.
		frappe.get_doc({
			"doctype": "Attendance Request", "employee": self.rep_a.name, "company": self.COMPANY,
			"from_date": "2026-12-02", "to_date": "2026-12-02", "reason": "Work From Home",
		}).insert(ignore_permissions=True)

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_manager_overview_scoped_to_direct_reports(self):
		from hrms.team_reports import team_overview

		frappe.set_user(self.MGR_EMAIL)
		res = team_overview("2026-01-01", "2026-12-31")
		frappe.set_user("Administrator")

		self.assertFalse(res["empty"])
		lu_names = {r["employee_name"] for r in res["leave_usage"]["rows"]}
		exp_names = {r["employee_name"] for r in res["expense_summary"]}
		self.assertEqual(lu_names, {self.rep_a.employee_name, self.rep_b.employee_name})
		self.assertEqual(exp_names, {self.rep_a.employee_name, self.rep_b.employee_name})
		# The employee reporting to a DIFFERENT manager must never leak in.
		self.assertNotIn(self.unrelated.employee_name, lu_names)
		self.assertNotIn(self.unrelated.employee_name, exp_names)
		self.assertIsInstance(res["attendance"], list)

	def test_pending_wfh_request_surfaces_in_aging(self):
		from hrms.team_reports import team_overview

		frappe.set_user(self.MGR_EMAIL)
		res = team_overview("2026-01-01", "2026-12-31")
		frappe.set_user("Administrator")

		aging = res["pending_aging"]
		mine = [p for p in aging if p["employee_name"] == self.rep_a.employee_name]
		self.assertTrue(mine, aging)
		self.assertEqual(mine[0]["type"], "Work from home")
		self.assertGreaterEqual(mine[0]["waiting_days"], 0)
		self.assertNotIn(self.unrelated.employee_name, {p["employee_name"] for p in aging})

	def test_non_manager_gets_empty(self):
		from hrms.team_reports import team_overview

		# report A has no direct reports of their own -> empty overview.
		frappe.set_user(self.REP_EMAIL)
		res = team_overview("2026-01-01", "2026-12-31")
		frappe.set_user("Administrator")

		self.assertTrue(res["empty"])
		self.assertEqual(res["attendance"], [])
		self.assertEqual(res["pending_aging"], [])
		self.assertEqual(res["leave_usage"]["rows"], [])
		self.assertEqual(res["expense_summary"], [])

	def test_rejects_reversed_date_range(self):
		from hrms.team_reports import team_overview

		frappe.set_user(self.MGR_EMAIL)
		with self.assertRaises(frappe.ValidationError):
			team_overview("2026-12-31", "2026-01-01")
		frappe.set_user("Administrator")

	def test_rejects_caller_with_no_employee(self):
		from hrms.team_reports import team_overview

		email = "team.overview.test.noemp@example.com"
		self._user(email, "NoEmp")
		frappe.set_user(email)
		with self.assertRaises(frappe.ValidationError):
			team_overview("2026-01-01", "2026-12-31")
		frappe.set_user("Administrator")
