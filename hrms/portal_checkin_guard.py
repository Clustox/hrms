"""Server-side gate for self-service (portal / PWA) Employee Checkins.

The /hrms app lets an employee punch in/out from the browser. That is only meant
for a day the employee is approved to work from home -- normal office attendance
is captured by the biometric device. The old Ionic app hid the button when the
employee had no approved WFH request; the makeover rewrite dropped that gate, so
any employee could punch from the app on any day (CT-00339 Abuzar Asif did, with
no WFH request). This re-adds the rule and, unlike the old front-end-only gate,
*enforces* it on insert so it can't be bypassed by calling the API directly.

A punch is blocked only when it is a genuine self-service portal punch:
  * no `device_id`           -> biometric / tagged-import rows (device_id set) are
                                office attendance and always allowed;
  * not `ignore_permissions` -> system paths (missed-punch approval, historical
                                imports/backfills) insert with ignore_permissions
                                and are always allowed;
  * the session user is the employee punching for themselves -- an approver or HR
                                creating a checkin for someone else is not gated;
  * the user is not HR / System Manager -- admins may always create checkins.

When all of those hold, the punch is allowed iff `has_approved_wfh_today` is true,
which already folds in the per-employee `custom_allow_portal_checkin` exemption and
the overnight-session case (a post-midnight check-out of a WFH day's open session).
"""

import frappe
from frappe import _

from hrms.hr.doctype.attendance_request.attendance_request import has_approved_wfh_today

_PRIVILEGED_ROLES = {"System Manager", "HR Manager", "HR User"}


def _is_self_service_portal_punch(doc) -> bool:
	"""True only for an employee punching for their own user from the portal."""
	if doc.get("device_id"):
		return False
	if doc.flags.get("ignore_permissions"):
		return False
	user = frappe.session.user
	if user in ("Administrator", "Guest"):
		return False
	if _PRIVILEGED_ROLES & set(frappe.get_roles(user)):
		return False
	emp_user = frappe.db.get_value("Employee", doc.employee, "user_id")
	return bool(emp_user) and emp_user == user


def guard_portal_checkin(doc, method=None):
	"""Employee Checkin before_insert hook: block a self-service portal punch
	unless the employee is allowed to use the portal today."""
	if not _is_self_service_portal_punch(doc):
		return
	if has_approved_wfh_today(doc.employee):
		return
	frappe.throw(
		_(
			"App check-in is only available on days you have an approved "
			"Work From Home request. Your office attendance is recorded "
			"automatically by the biometric device."
		),
		title=_("Check-in not allowed"),
	)


@frappe.whitelist()
def portal_checkin_status() -> dict:
	"""Whether the current user may use the app's manual Check-in/out today.
	Drives the /hrms Home button (see frontend-next src/utils/checkinGate.js)."""
	employee = frappe.db.get_value("Employee", {"user_id": frappe.session.user}, "name")
	if not employee:
		return {"allowed": False, "reason": "no-employee"}
	if has_approved_wfh_today(employee):
		return {"allowed": True, "reason": "wfh-or-exempt"}
	return {"allowed": False, "reason": "no-wfh"}
