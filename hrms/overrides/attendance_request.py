"""Repurpose Attendance Request as an employee "punch request".

When `custom_is_punch_request` is set (the /hrms PWA "Request Attendance /
fix a missed punch" form), the request carries a single date + punch type
(check-in / check-out) + time. Its native date-range behaviour (marking
Attendance, shift/overlap validations) is skipped; instead, submitting the
request (the approval step) creates the corresponding Employee Checkin. This
gives ESS employees a manager-approved path to log a missed punch, since they
cannot create Employee Checkin rows directly.

Registered via hooks.py `override_doctype_class`. Non-punch Attendance Requests
keep the stock behaviour untouched.
"""

import frappe
from frappe import _
from frappe.utils import get_datetime

from hrms.hr.doctype.attendance_request.attendance_request import AttendanceRequest

LOG_TYPE_MAP = {"Check-in": "IN", "Check-out": "OUT"}


def _office_coordinates():
	"""Coordinates to stamp on a system-created punch checkin when
	HR Settings.allow_geolocation_tracking makes lat/long mandatory on every
	Employee Checkin. A punch request is a manager-approved office punch with no
	captured GPS, so we use the office's Shift Location coordinates (the same
	approach the biometric sync takes). That Shift Location is unassigned, so no
	geofence radius check fires -- the coordinates only satisfy the mandatory
	rule. Returns (lat, lon), or (None, None) if no office location is set.
	"""
	loc = frappe.get_all(
		"Shift Location",
		filters={"latitude": ["!=", 0], "longitude": ["!=", 0]},
		fields=["latitude", "longitude"],
		limit=1,
	)
	return (loc[0].latitude, loc[0].longitude) if loc else (None, None)


class PunchAttendanceRequest(AttendanceRequest):
	def validate(self):
		if self.get("custom_is_punch_request"):
			self._validate_punch_request()
			return
		super().validate()

	def on_submit(self):
		if self.get("custom_is_punch_request"):
			self._create_punch_checkin()
			self._reconcile_attendance()
			return
		super().on_submit()

	def on_cancel(self):
		if self.get("custom_is_punch_request"):
			self._remove_punch_checkin()
			return
		super().on_cancel()

	# ---- punch-request behaviour ----
	def _validate_punch_request(self):
		if not self.from_date:
			frappe.throw(_("Select the date for the punch request."))
		self.to_date = self.from_date  # single day
		if not self.get("custom_log_type"):
			frappe.throw(_("Select whether this is a check-in or a check-out."))
		if not self.get("custom_punch_time"):
			frappe.throw(_("Enter the punch time."))

	def _create_punch_checkin(self):
		# Idempotent: don't create a second checkin on re-submit / amend.
		if self.get("custom_created_checkin") and frappe.db.exists(
			"Employee Checkin", self.custom_created_checkin
		):
			return

		log_type = LOG_TYPE_MAP.get(self.custom_log_type, "IN")
		punch_dt = get_datetime(f"{self.from_date} {self.custom_punch_time}")

		checkin = frappe.new_doc("Employee Checkin")
		checkin.employee = self.employee
		checkin.log_type = log_type
		checkin.time = punch_dt
		# HR Settings.allow_geolocation_tracking makes lat/long mandatory on every
		# Employee Checkin; a punch request carries no GPS, so stamp the office
		# coordinates to satisfy that rule (see _office_coordinates). Without this,
		# approving a missed-punch request throws "Latitude and longitude values
		# are required for checking in."
		if frappe.db.get_single_value("HR Settings", "allow_geolocation_tracking"):
			lat, lon = _office_coordinates()
			if lat is not None and lon is not None:
				checkin.latitude = lat
				checkin.longitude = lon
		# Approval of the request is the authority to log the punch; the
		# requesting employee cannot create checkins directly.
		checkin.insert(ignore_permissions=True)

		self.db_set("custom_created_checkin", checkin.name)
		frappe.msgprint(
			_("{0} logged at {1}.").format(self.custom_log_type, punch_dt),
			alert=True,
		)

	def _remove_punch_checkin(self):
		name = self.get("custom_created_checkin")
		if name and frappe.db.exists("Employee Checkin", name):
			frappe.delete_doc("Employee Checkin", name, ignore_permissions=True, force=True)
		self.db_set("custom_created_checkin", None)

	def _reconcile_attendance(self):
		"""Recompute the day's Attendance from its checkins after a punch is logged.

		A missed-punch is usually filed for a day already marked **Absent** (the
		auto-attendance sweep ran before the punch existed). Creating the checkin
		does NOT fix that: auto-attendance never re-touches a day that already has
		an Attendance row, so the day stays Absent at 0h despite a full punch pair.
		Here we recompute that day from ALL its checkins and replace the stale row.

		Never overrides a leave/attendance-request day (On Leave / Work From Home /
		On Duty); only recomputes checkin-derived statuses. Best-effort: a failure
		here must not block the punch itself (the checkin is the primary action)."""
		try:
			reconcile_attendance_from_checkins(self.employee, self.from_date)
		except Exception:
			frappe.log_error(
				title=f"punch-request attendance reconcile failed ({self.name})",
				message=frappe.get_traceback(),
			)


# Statuses that come from a leave or a non-punch attendance request -- a missed
# punch must never overwrite them.
_PROTECTED_STATUSES = {"On Leave", "Work From Home", "On Duty", "Half Day"}


def _day_checkins(employee, attendance_date):
	"""Checkins belonging to the SHIFT OCCURRENCE on attendance_date.

	Shifts here can run past midnight (e.g. 14:00-23:00 but people punch out
	after 00:00), so a checkin is grouped by its shift_start date, NOT its clock
	date -- otherwise a post-midnight checkout from the previous day's shift would
	be swept into this day, inflating hours and stealing the prior day's punch.
	Checkins with no shift fall back to clock date."""
	day0 = f"{attendance_date} 00:00:00"
	day1 = f"{attendance_date} 23:59:59"
	return frappe.db.sql(
		"""
		select name, employee, log_type, time
		from `tabEmployee Checkin`
		where employee = %(emp)s and (
			(shift_start is not null and shift_start between %(d0)s and %(d1)s)
			or (shift_start is null and time between %(d0)s and %(d1)s)
		)
		order by time
		""",
		{"emp": employee, "d0": day0, "d1": day1},
		as_dict=True,
	)


def _status_from_logs(logs, shift_name):
	"""(status, working_hours, in_time, out_time) for a day's checkins, using the
	shift's thresholds -- the same rule as ShiftType.get_attendance (late/early
	marking aside). No shift config -> any worked time counts as Present."""
	from hrms.hr.doctype.employee_checkin.employee_checkin import calculate_working_hours

	shift = None
	if shift_name:
		shift = frappe.db.get_value(
			"Shift Type",
			shift_name,
			[
				"determine_check_in_and_check_out",
				"working_hours_calculation_based_on",
				"working_hours_threshold_for_absent",
				"working_hours_threshold_for_half_day",
			],
			as_dict=True,
		)
	in_out_type = shift.determine_check_in_and_check_out if shift else "Alternating entries as IN and OUT during the same shift"
	calc_type = shift.working_hours_calculation_based_on if shift else "First Check-in and Last Check-out"
	hours, in_time, out_time = calculate_working_hours(logs, in_out_type, calc_type)

	absent_th = shift.working_hours_threshold_for_absent if shift else 0
	half_th = shift.working_hours_threshold_for_half_day if shift else 0
	if absent_th and hours < absent_th:
		return "Absent", hours, in_time, out_time
	if half_th and hours < half_th:
		return "Half Day", hours, in_time, out_time
	return "Present", hours, in_time, out_time


def reconcile_attendance_from_checkins(employee, attendance_date):
	"""Replace a checkin-derived Attendance for (employee, date) with one freshly
	computed from that day's Employee Checkins, linking the checkins. Returns the
	recomputed status, or None if nothing was changed. Idempotent / safe to re-run.
	Shared by the punch-request on_submit and the one-off cleanup of stuck days."""
	existing = frappe.db.get_value(
		"Attendance",
		{"employee": employee, "attendance_date": attendance_date, "docstatus": 1},
		["name", "status", "shift"],
		as_dict=True,
	)
	if not existing or existing.status in _PROTECTED_STATUSES:
		return None

	logs = _day_checkins(employee, attendance_date)
	if not logs:
		return None

	shift_name = existing.shift or frappe.db.get_value("Employee", employee, "default_shift")
	status, hours, in_time, out_time = _status_from_logs(logs, shift_name)
	if status == existing.status and status == "Absent":
		return None  # genuinely absent (not enough hours) -- leave the row as it is

	# Replace the stale row, then let mark_attendance_and_link_log re-create it and
	# link the checkins (so auto-attendance won't double-process them).
	from hrms.hr.doctype.employee_checkin.employee_checkin import mark_attendance_and_link_log

	att = frappe.get_doc("Attendance", existing.name)
	att.flags.ignore_permissions = True
	att.cancel()
	frappe.delete_doc("Attendance", existing.name, ignore_permissions=True, force=True)
	mark_attendance_and_link_log(
		logs, status, attendance_date, working_hours=hours, in_time=in_time, out_time=out_time, shift=shift_name
	)
	return status
