import frappe
from frappe.tests.utils import FrappeTestCase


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


def _emp(first, user=None, reports_to=None):
	d = frappe.get_doc(
		{
			"doctype": "Employee",
			"first_name": first,
			"company": _co(),
			"status": "Active",
			"date_of_joining": "2026-01-01",
			"gender": "Male",
			"date_of_birth": "1995-01-01",
		}
	)
	if user:
		d.user_id = user
	if reports_to:
		d.reports_to = reports_to
	d.flags.ignore_mandatory = True
	d.insert(ignore_permissions=True)
	return d.name


def _leave(emp, lt, frm, to, days=1, status="Pending"):
	d = frappe.get_doc(
		{
			"doctype": "Leave Application",
			"employee": emp,
			"leave_type": lt,
			"from_date": frm,
			"to_date": to,
			"total_leave_days": days,
			"description": "t",
			"status": status,
		}
	)
	d.flags.ignore_validate = True
	d.flags.ignore_mandatory = True
	d.flags.ignore_permissions = True
	d.insert()
	return d.name


def _wfh(emp, frm, to, status="Pending"):
	d = frappe.get_doc(
		{
			"doctype": "Attendance Request",
			"employee": emp,
			"from_date": frm,
			"to_date": to,
			"reason": "Work From Home",
			"status": status,
			"explanation": "t",
		}
	)
	d.flags.ignore_validate = True
	d.flags.ignore_mandatory = True
	d.flags.ignore_permissions = True
	d.insert()
	return d.name


def _punch(emp, day, log_type="Check-in", time="09:00:00", status="Pending"):
	d = frappe.get_doc(
		{
			"doctype": "Attendance Request",
			"employee": emp,
			"from_date": day,
			"to_date": day,
			"reason": "Missed Punch",
			"status": status,
			"explanation": "t",
			"custom_is_punch_request": 1,
			"custom_log_type": log_type,
			"custom_punch_time": time,
		}
	)
	d.flags.ignore_validate = True
	d.flags.ignore_mandatory = True
	d.flags.ignore_permissions = True
	d.insert()
	return d.name


_NAMES = ("MgrInbox", "RepOne", "RepTwo", "OtherInbox")
_EMAILS = ("mgr_inbox@example.com", "other_inbox@example.com")


def _purge():
	# bulk_decision commits per item, and approving a punch request submits it
	# (docstatus 1) + logs an Employee Checkin -- both survive FrappeTestCase
	# rollback. Purge any leftovers so each run starts clean (idempotent):
	# cancel submitted lifecycle docs before deleting, and drop test check-ins.
	emps = frappe.get_all("Employee", filters={"employee_name": ["in", list(_NAMES)]}, pluck="name")
	emps += [e for em in _EMAILS for e in frappe.get_all("Employee", filters={"user_id": em}, pluck="name")]
	emps = list(set(emps))
	frappe.flags.mute_emails = 1
	try:
		for e in emps:
			for dt in ("Leave Application", "Attendance Request"):
				for d in frappe.get_all(dt, filters={"employee": e}, fields=["name", "docstatus"]):
					if d.docstatus == 1:  # cancel first -- a submitted doc can't be deleted
						try:
							frappe.get_doc(dt, d.name).cancel()
						except Exception:
							pass
					frappe.delete_doc(dt, d.name, force=True, ignore_permissions=True, delete_permanently=True)
			# punch-request approval logs a check-in; clear any attendance/check-ins too
			for dt in ("Attendance", "Employee Checkin"):
				for d in frappe.get_all(dt, filters={"employee": e}, pluck="name"):
					frappe.delete_doc(dt, d, force=True, ignore_permissions=True, delete_permanently=True)
			frappe.db.set_value("Employee", e, "reports_to", None)
		for e in emps:
			frappe.delete_doc("Employee", e, force=True, ignore_permissions=True, delete_permanently=True)
		frappe.db.commit()
	finally:
		frappe.flags.mute_emails = 0


class TestApprovalsInbox(FrappeTestCase):
	def setUp(self):
		_purge()
		if not frappe.db.exists("Leave Type", "Annual Leave"):
			frappe.get_doc({"doctype": "Leave Type", "leave_type_name": "Annual Leave"}).insert(ignore_permissions=True)
		self.mgr_user = _user("mgr_inbox@example.com")
		self.mgr = _emp("MgrInbox", user=self.mgr_user)
		self.r1 = _emp("RepOne", reports_to=self.mgr)
		self.r2 = _emp("RepTwo", reports_to=self.mgr)
		self.other = _emp("OtherInbox")  # not a report of mgr
		self.leave = _leave(self.r1, "Annual Leave", "2026-12-10", "2026-12-10")
		self.wfh = _wfh(self.r2, "2026-12-11", "2026-12-11")
		self.foreign_leave = _leave(self.other, "Annual Leave", "2026-12-12", "2026-12-12")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_pending_approvals_for_manager(self):
		from hrms.api import get_pending_approvals

		frappe.set_user(self.mgr_user)
		rows = get_pending_approvals()
		ids = {r["id"] for r in rows}
		self.assertIn(self.leave, ids)
		self.assertIn(self.wfh, ids)
		self.assertNotIn(self.foreign_leave, ids)
		self.assertEqual(len(rows), 2, rows)

	def test_punch_request_in_pending(self):
		from hrms.api import get_pending_approvals

		# A missed-punch request is an Attendance Request with custom_is_punch_request=1
		# and reason "Missed Punch" (not "Work From Home"); it must still reach the inbox.
		punch = _punch(self.r1, "2026-12-11", "Check-in", "09:00:00")
		frappe.set_user(self.mgr_user)
		rows = get_pending_approvals()
		by_id = {r["id"]: r for r in rows}
		self.assertIn(punch, by_id)
		self.assertEqual(by_id[punch]["type"], "Missed punch")
		self.assertEqual(by_id[punch]["doctype"], "Attendance Request")
		self.assertIn("Check-in", by_id[punch]["detail"])
		# leave + wfh (from setUp) + the punch request
		self.assertEqual(len(rows), 3, rows)

	def test_punch_request_in_decided(self):
		from hrms.api import get_decided_approvals

		punch = _punch(self.r1, "2026-12-15", "Check-out", "18:30:00", status="Approved")
		frappe.set_user(self.mgr_user)
		by_id = {r["id"]: r for r in get_decided_approvals()}
		self.assertIn(punch, by_id)
		self.assertEqual(by_id[punch]["type"], "Missed punch")
		self.assertEqual(by_id[punch]["status"], "Approved")
		self.assertIn("Check-out", by_id[punch]["detail"])

	def test_manager_can_approve_punch_request(self):
		"""A missed-punch request is approvable by the employee's own manager
		(not HR-only); approving it logs the missed Employee Checkin."""
		from hrms.hr.doctype.attendance_request.attendance_request import set_wfh_decision

		punch = _punch(self.r1, "2026-12-18", "Check-in", "09:15:00")
		frappe.flags.mute_emails = 1
		try:
			frappe.set_user(self.mgr_user)
			result = set_wfh_decision(punch, "Approved")
		finally:
			frappe.set_user("Administrator")
			frappe.flags.mute_emails = 0

		self.assertEqual(result, "Approved")
		doc = frappe.get_doc("Attendance Request", punch)
		self.assertEqual(doc.status, "Approved")
		self.assertEqual(doc.docstatus, 1)
		# approval created the corrected check-in
		self.assertTrue(doc.get("custom_created_checkin"))
		ck = frappe.get_doc("Employee Checkin", doc.custom_created_checkin)
		self.assertEqual(ck.employee, self.r1)
		self.assertEqual(ck.log_type, "IN")
		self.assertEqual(str(ck.time), "2026-12-18 09:15:00")

	def test_manager_can_reject_punch_request(self):
		"""Rejecting a missed-punch leaves it unsubmitted with no check-in created."""
		from hrms.hr.doctype.attendance_request.attendance_request import set_wfh_decision

		punch = _punch(self.r2, "2026-12-19", "Check-out", "18:30:00")
		frappe.set_user(self.mgr_user)
		result = set_wfh_decision(punch, "Rejected")
		frappe.set_user("Administrator")

		self.assertEqual(result, "Rejected")
		doc = frappe.get_doc("Attendance Request", punch)
		self.assertEqual(doc.status, "Rejected")
		self.assertEqual(doc.docstatus, 0)
		self.assertFalse(doc.get("custom_created_checkin"))

	def test_non_approver_cannot_approve_punch_request(self):
		"""Someone who is neither the employee's approver nor HR still can't approve."""
		from hrms.hr.doctype.attendance_request.attendance_request import set_wfh_decision

		outsider = _user("other_inbox@example.com")
		frappe.db.set_value("Employee", self.other, "user_id", outsider)
		punch = _punch(self.r1, "2026-12-20", "Check-in", "09:00:00")
		frappe.set_user(outsider)
		with self.assertRaises(frappe.PermissionError):
			set_wfh_decision(punch, "Approved")
		frappe.set_user("Administrator")

	def test_non_manager_gets_empty(self):
		from hrms.api import get_pending_approvals

		other_user = _user("other_inbox@example.com")
		frappe.db.set_value("Employee", self.other, "user_id", other_user)
		frappe.set_user(other_user)
		self.assertEqual(get_pending_approvals(), [])

	def test_decided_approvals_for_manager(self):
		from hrms.api import get_decided_approvals

		# approved + rejected requests of direct reports should appear in history;
		# the still-Pending ones (from setUp) must NOT; a foreign emp's decided one must NOT.
		appr = _leave(self.r1, "Annual Leave", "2026-12-20", "2026-12-20", status="Approved")
		rej = _wfh(self.r2, "2026-12-21", "2026-12-21", status="Rejected")
		foreign = _leave(self.other, "Annual Leave", "2026-12-22", "2026-12-22", status="Approved")

		frappe.set_user(self.mgr_user)
		rows = get_decided_approvals()
		by_id = {r["id"]: r for r in rows}
		self.assertIn(appr, by_id)
		self.assertIn(rej, by_id)
		self.assertNotIn(self.leave, by_id)  # pending, excluded from history
		self.assertNotIn(self.wfh, by_id)  # pending, excluded from history
		self.assertNotIn(foreign, by_id)  # not a direct report
		self.assertEqual(by_id[appr]["status"], "Approved")
		self.assertEqual(by_id[appr]["type"], "Leave")
		self.assertEqual(by_id[rej]["status"], "Rejected")
		self.assertEqual(by_id[rej]["type"], "Work from home")

	def test_decided_approvals_respects_limit(self):
		from hrms.api import get_decided_approvals

		for i in range(3):
			_leave(self.r1, "Annual Leave", f"2026-11-0{i+1}", f"2026-11-0{i+1}", status="Approved")
		frappe.set_user(self.mgr_user)
		self.assertEqual(len(get_decided_approvals(limit=2)), 2)
		# An over-cap limit is clamped (not rejected), so the "Load more" paging that
		# grows the limit keeps working instead of erroring deep in the history.
		self.assertEqual(len(get_decided_approvals(limit=10**9)), 3)

	def test_decided_non_manager_empty(self):
		from hrms.api import get_decided_approvals

		other_user = _user("other_inbox@example.com")
		frappe.db.set_value("Employee", self.other, "user_id", other_user)
		frappe.set_user(other_user)
		self.assertEqual(get_decided_approvals(), [])

	def test_bulk_decision_partial_failure(self):
		from hrms.api import bulk_decision

		frappe.set_user(self.mgr_user)
		items = [
			{"doctype": "Leave Application", "name": self.leave},  # a direct report's -> allowed
			{"doctype": "Leave Application", "name": self.foreign_leave},  # not a report -> denied
		]
		res = bulk_decision(frappe.as_json(items), "reject")
		self.assertIn(self.leave, res["done"])
		self.assertEqual([f["name"] for f in res["failed"]], [self.foreign_leave])
		self.assertEqual(frappe.db.get_value("Leave Application", self.leave, "status"), "Rejected")
		# the denied one is untouched
		self.assertEqual(frappe.db.get_value("Leave Application", self.foreign_leave, "status"), "Pending")

	def test_humanize_decision_error(self):
		from hrms.api import _humanize_decision_error

		# The WFH-over-leave case arrives as a raw msgprint table repr; it must
		# become one readable sentence, not a list.
		table = "[['Date', 'Reason', 'Action'], ['02 Dec 2026', 'On Leave', 'Skip']]"
		msg = _humanize_decision_error(Exception(table))
		self.assertIn("leave", msg.lower())
		self.assertNotIn("[", msg)
		self.assertNotIn("Action", msg)

		self.assertIn("holiday", _humanize_decision_error(Exception("[['x','Holiday','Skip']]")).lower())
		# HTML is stripped; a plain permission message passes through readably.
		self.assertEqual(
			_humanize_decision_error(Exception("<b>You are not an approver for this request.</b>")),
			"You are not an approver for this request.",
		)
		# An unrecognised structured blob falls back to a safe generic, never a repr.
		generic = _humanize_decision_error(Exception("{'weird': 'object'}"))
		self.assertNotIn("{", generic)
