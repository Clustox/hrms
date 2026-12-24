import frappe
from frappe.tests.utils import FrappeTestCase

import hrms.portal_checkin_guard as guard
from hrms.portal_checkin_guard import guard_portal_checkin, portal_checkin_status


def _co():
	return frappe.db.get_value("Company", {}, "name")


def _user(email):
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{
				"doctype": "User",
				"email": email,
				"first_name": email.split("@")[0],
				"send_welcome_email": 0,
				"roles": [{"role": "Employee"}],
			}
		).insert(ignore_permissions=True)
	return email


def _emp(first, user=None, allow_portal=0):
	# Reuse an existing Employee for this user if present. These tests run against
	# a real dev site where FrappeTestCase's per-test rollback does not reliably
	# undo the insert, so creating by a unique user_id each run would collide.
	existing = frappe.db.get_value("Employee", {"user_id": user}, "name") if user else None
	if existing:
		frappe.db.set_value("Employee", existing, "custom_allow_portal_checkin", allow_portal)
		return existing
	d = frappe.get_doc(
		{
			"doctype": "Employee",
			"first_name": first,
			"company": _co(),
			"status": "Active",
			"date_of_joining": "2026-01-01",
			"gender": "Male",
			"date_of_birth": "1995-01-01",
			"custom_allow_portal_checkin": allow_portal,
		}
	)
	if user:
		d.user_id = user
	d.flags.ignore_mandatory = True
	d.insert(ignore_permissions=True)
	return d.name


class TestPortalCheckinGuard(FrappeTestCase):
	def setUp(self):
		frappe.flags.mute_emails = 1
		self._orig_wfh = guard.has_approved_wfh_today
		self._orig_user = frappe.session.user
		self.user = _user("pcg_emp@example.com")
		self.emp = _emp("PcgEmp", user=self.user)

	def tearDown(self):
		guard.has_approved_wfh_today = self._orig_wfh
		frappe.set_user(self._orig_user)

	def _doc(self, **kw):
		d = frappe.new_doc("Employee Checkin")
		d.employee = kw.get("employee", self.emp)
		d.log_type = "IN"
		d.time = frappe.utils.now_datetime()
		if "device_id" in kw:
			d.device_id = kw["device_id"]
		if kw.get("ignore_permissions"):
			d.flags.ignore_permissions = True
		return d

	# --- the bug: a self-service portal punch with no WFH must be blocked ---
	def test_self_service_portal_punch_without_wfh_is_blocked(self):
		guard.has_approved_wfh_today = lambda e: False
		frappe.set_user(self.user)
		self.assertRaises(frappe.ValidationError, guard_portal_checkin, self._doc())

	def test_allowed_when_wfh_or_exemption_grants_it(self):
		guard.has_approved_wfh_today = lambda e: True
		frappe.set_user(self.user)
		guard_portal_checkin(self._doc())  # no throw

	# --- exempt paths: never blocked even without WFH ---
	def test_biometric_punch_with_device_id_is_allowed(self):
		guard.has_approved_wfh_today = lambda e: False
		frappe.set_user(self.user)
		guard_portal_checkin(self._doc(device_id="uface800_gulberg"))  # no throw

	def test_ignore_permissions_path_is_allowed(self):
		# missed-punch approval / historical imports insert with ignore_permissions
		guard.has_approved_wfh_today = lambda e: False
		frappe.set_user(self.user)
		guard_portal_checkin(self._doc(ignore_permissions=True))  # no throw

	def test_checkin_for_another_employee_is_not_self_service(self):
		# an approver / someone else creating a checkin for a different employee
		other = _emp("PcgOther", user=_user("pcg_other@example.com"))
		guard.has_approved_wfh_today = lambda e: False
		frappe.set_user(self.user)
		guard_portal_checkin(self._doc(employee=other))  # no throw

	def test_hr_user_is_not_gated(self):
		guard.has_approved_wfh_today = lambda e: False
		hr = _user("pcg_hr@example.com")
		frappe.get_doc("User", hr).add_roles("HR User")
		hr_emp = _emp("PcgHr", user=hr)
		frappe.set_user(hr)
		guard_portal_checkin(self._doc(employee=hr_emp))  # no throw

	# --- status endpoint drives the UI; uses the real has_approved_wfh_today ---
	def test_status_blocks_plain_employee_without_wfh(self):
		frappe.set_user(self.user)
		self.assertEqual(portal_checkin_status(), {"allowed": False, "reason": "no-wfh"})

	def test_status_allows_portal_exempt_employee(self):
		exempt_user = _user("pcg_exempt@example.com")
		_emp("PcgExempt", user=exempt_user, allow_portal=1)
		frappe.set_user(exempt_user)
		self.assertEqual(portal_checkin_status(), {"allowed": True, "reason": "wfh-or-exempt"})
