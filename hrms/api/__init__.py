from datetime import timedelta

import frappe
from frappe import _
from frappe.model import get_permitted_fields
from frappe.model.workflow import get_workflow_name
from frappe.query_builder import Order
from frappe.utils import add_days, cint, date_diff, get_datetime, getdate, now_datetime, strip_html, today

from erpnext.setup.doctype.employee.employee import get_holiday_list_for_employee

from hrms.hr.utils import get_checkin_location_labels
from hrms.overnight_attendance import SESSION_MAX_HOURS

SUPPORTED_FIELD_TYPES = [
	"Link",
	"Select",
	"Small Text",
	"Text",
	"Long Text",
	"Text Editor",
	"Table",
	"Check",
	"Data",
	"Float",
	"Int",
	"Section Break",
	"Date",
	"Time",
	"Datetime",
	"Currency",
]


@frappe.whitelist()
def get_current_user_info() -> dict:
	current_user = frappe.session.user
	user = frappe.db.get_value(
		"User", current_user, ["name", "first_name", "full_name", "user_image"], as_dict=True
	)
	user["roles"] = frappe.get_roles(current_user)

	return user


@frappe.whitelist()
def get_current_employee_info() -> dict:
	current_user = frappe.session.user
	employee = frappe.db.get_value(
		"Employee",
		{"user_id": current_user, "status": "Active"},
		[
			"name",
			"first_name",
			"employee_name",
			"designation",
			"department",
			"company",
			"reports_to",
			"user_id",
		],
		as_dict=True,
	)
	return employee


@frappe.whitelist()
def get_all_employees() -> list[dict]:
	# Clustox: ignore_permissions so the company directory / org chart still
	# lists everyone even though the Employee doctype is record-scoped for
	# self-service employees (see setup/permissions/apply_self_service.py).
	# Only these 9 non-confidential fields are ever returned here.
	return frappe.get_list(
		"Employee",
		fields=[
			"name",
			"employee_name",
			"designation",
			"department",
			"company",
			"reports_to",
			"user_id",
			"image",
			"status",
		],
		limit=999999,
		ignore_permissions=True,
	)


@frappe.whitelist()
def get_reports_to_employee_name(employee: str) -> str:
	reports_to = frappe.db.get_value(
		"Employee", {"user_id": frappe.session.user, "status": "Active"}, "reports_to"
	)
	if not reports_to or reports_to != employee:
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	return frappe.db.get_value("Employee", employee, "employee_name") or ""


def get_current_employee() -> str:
	employee = get_current_employee_info().get("name")
	if not employee:
		frappe.throw(_("Employee not found"), frappe.PermissionError)
	return employee


# HR Settings
@frappe.whitelist()
def get_hr_settings() -> dict:
	settings = frappe.db.get_singles_dict("HR Settings", cast=True)
	return frappe._dict(
		allow_employee_checkin_from_mobile_app=settings.allow_employee_checkin_from_mobile_app,
		allow_geolocation_tracking=settings.allow_geolocation_tracking,
		prevent_self_leave_approval=settings.prevent_self_leave_approval,
	)


# Notifications
@frappe.whitelist()
def get_unread_notifications_count() -> int:
	return frappe.db.count(
		"PWA Notification",
		{"to_user": frappe.session.user, "read": 0},
	)


@frappe.whitelist()
def mark_all_notifications_as_read() -> None:
	frappe.db.set_value(
		"PWA Notification",
		{"to_user": frappe.session.user, "read": 0},
		"read",
		1,
		update_modified=False,
	)


@frappe.whitelist()
def are_push_notifications_enabled() -> bool:
	try:
		return frappe.db.get_single_value("Push Notification Settings", "enable_push_notification_relay")
	except frappe.DoesNotExistError:
		# push notifications are not supported in the current framework version
		return False


# Attendance
@frappe.whitelist()
def get_attendance_calendar_events(from_date: str, to_date: str) -> dict[str, str]:
	employee = get_current_employee()
	holidays = get_holidays_for_calendar(employee, from_date, to_date)
	attendance = get_attendance_for_calendar(employee, from_date, to_date)
	events = {}

	date = getdate(from_date)
	while date_diff(to_date, date) >= 0:
		date_str = date.strftime("%Y-%m-%d")
		if date in attendance:
			events[date_str] = attendance[date]
		elif date in holidays:
			events[date_str] = "Holiday"
		date = add_days(date, 1)

	return events


def get_attendance_for_calendar(employee: str, from_date: str, to_date: str) -> list[dict[str, str]]:
	attendance = frappe.get_all(
		"Attendance",
		{"employee": employee, "attendance_date": ["between", [from_date, to_date]], "docstatus": 1},
		["attendance_date", "status"],
	)
	return {d["attendance_date"]: d["status"] for d in attendance}


@frappe.whitelist()
def get_attendance_timesheet(from_date: str, to_date: str) -> list[dict]:
	"""Per-day check-in/check-out/worked-hours for the current employee -- see
	_get_employee_attendance_timesheet for the shared implementation."""
	return _get_employee_attendance_timesheet(get_current_employee(), from_date, to_date)


@frappe.whitelist()
def get_team_member_attendance_timesheet(employee: str, from_date: str, to_date: str) -> list[dict]:
	"""Same per-day rows as get_attendance_timesheet, for a direct report's
	drill-down from the Team Timesheet view -- only their own manager (or HR)
	may look up someone else's log this way."""
	manager = get_current_employee()
	hr_roles = {"HR Manager", "HR User", "System Manager"}
	if not hr_roles & set(frappe.get_roles()):
		if frappe.db.get_value("Employee", employee, "reports_to") != manager:
			frappe.throw(_("Not permitted to view this employee's timesheet"), frappe.PermissionError)

	return _get_employee_attendance_timesheet(employee, from_date, to_date)


def _get_employee_attendance_timesheet(employee: str, from_date: str, to_date: str) -> list[dict]:
	"""Per-day check-in/check-out/worked-hours for one employee -- the "basic"
	timesheet view (Date, Check-in, Check-out, Worked Hours), built primarily
	from Attendance's own in_time/out_time/working_hours rather than
	re-deriving them from raw Employee Checkin rows.

	A day can have checkins but no Attendance record at all -- nothing on
	this site auto-creates one from a checkin (that needs a Shift Type with
	auto-attendance configured, which isn't set up), so e.g. forgetting to
	check out just means no Attendance record ever gets made for that day.
	Those days are merged in from get_employee_checkin_history's grouping so
	they still show up here, just with `status: None` (no badge) instead of
	silently vanishing from the timesheet. A day fully covered by an approved
	leave and nothing else gets `status: "On Leave"` the same way.
	"""
	# In / out / worked-hours (and shift/shift_start/shift_end, used below for the
	# late-entry/early-exit flags) come from the day's check-ins, paired and capped
	# in _group_checkins_by_day -- NOT from Attendance's own working_hours, which
	# can carry bad values (e.g. multi-day spans) from the machine sync. Attendance
	# supplies only the day's status.
	checkin_by_date = {
		d["attendance_date"]: d for d in _group_checkins_by_day(employee, from_date, to_date)
	}

	status_by_date = {
		d["attendance_date"].isoformat(): d["status"]
		for d in frappe.get_all(
			"Attendance",
			filters={
				"employee": employee,
				"attendance_date": ["between", [from_date, to_date]],
				"docstatus": 1,
			},
			fields=["attendance_date", "status"],
		)
	}

	# Nothing on this site auto-creates an Attendance record from an approved
	# leave either, so a leave day otherwise has no row at all (no checkin, no
	# Attendance) and silently vanishes from the timesheet. Falls back to the
	# Leave Application itself for just those dates; an Attendance record's
	# own status (set e.g. by the shift auto-attendance job) always wins.
	leave_dates = _get_approved_leave_dates(employee, from_date, to_date)

	# Public holidays (and weekly-offs) in the range, so a holiday shows a "Holiday"
	# row instead of silently vanishing, and so a weekly-off day is never mislabelled
	# "Absent".
	holiday_map = _get_holiday_map(employee, from_date, to_date)

	emp = frappe.db.get_value("Employee", employee, ["date_of_joining", "relieving_date"], as_dict=True) or {}
	doj = getdate(emp.date_of_joining) if emp.get("date_of_joining") else None
	relieving = getdate(emp.relieving_date) if emp.get("relieving_date") else None
	today_date = getdate(today())

	shift_names = {day["shift"] for day in checkin_by_date.values() if day.get("shift")}
	grace_periods = _get_shift_grace_periods(shift_names)

	# Walk EVERY calendar day in the range (not just days that already have a row), so a
	# public holiday or a past working day with no logs gets an explicit row. Check-in
	# location labels are only needed for the days that actually have a punch.
	checkin_dates = [ds for ds in checkin_by_date if from_date <= ds <= to_date]
	in_loc_map = dict(
		zip(
			checkin_dates,
			get_checkin_location_labels(
				[
					{"employee": employee, "shift": checkin_by_date[ds].get("shift"), "date": ds, "latitude": checkin_by_date[ds].get("in_latitude"), "longitude": checkin_by_date[ds].get("in_longitude"), "device_id": checkin_by_date[ds].get("in_device_id")}
					for ds in checkin_dates
				]
			),
		)
	)
	out_loc_map = dict(
		zip(
			checkin_dates,
			get_checkin_location_labels(
				[
					{"employee": employee, "shift": checkin_by_date[ds].get("shift"), "date": ds, "latitude": checkin_by_date[ds].get("out_latitude"), "longitude": checkin_by_date[ds].get("out_longitude"), "device_id": checkin_by_date[ds].get("out_device_id")}
					for ds in checkin_dates
				]
			),
		)
	)

	rows = []
	day_date = getdate(from_date)
	end_date = getdate(to_date)
	while day_date <= end_date:
		date_str = day_date.isoformat()
		day = checkin_by_date.get(date_str)
		if day:
			late_entry, early_exit = _late_early_flags(day, grace_periods.get(day.get("shift")))
			status = status_by_date.get(date_str)
			if not status and date_str in leave_dates:
				status = "On Leave"
			status = _missing_punch_status(day, status)
			rows.append(
				{
					"attendance_date": date_str,
					"in_time": day.get("in_time"),
					"out_time": day.get("out_time"),
					"working_hours": day.get("working_hours"),
					"status": status,
					"late_entry": late_entry,
					"early_exit": early_exit,
					"in_location": in_loc_map.get(date_str),
					"out_location": out_loc_map.get(date_str),
				}
			)
		else:
			in_employment = (doj is None or day_date >= doj) and (relieving is None or day_date <= relieving)
			status = _no_log_day(
				status_by_date.get(date_str),
				date_str in leave_dates,
				holiday_map.get(date_str),
				day_date < today_date,
				day_date == today_date,
				in_employment,
			)
			if status is not None:
				rows.append(
					{
						"attendance_date": date_str,
						"in_time": None,
						"out_time": None,
						"working_hours": None,
						"status": status,
						"late_entry": False,
						"early_exit": False,
						"in_location": None,
						"out_location": None,
					}
				)
		day_date = add_days(day_date, 1)

	return sorted(rows, key=lambda r: str(r["attendance_date"]), reverse=True)


def _no_log_day(att_status, is_leave, holiday_weekly_off, is_past, is_today, in_employment):
	"""Status for a day that has NO check-in. `holiday_weekly_off`: None = not a holiday,
	True = weekly off (weekend), False = public holiday. Returns the status string, or None
	to omit the day. Rules: weekends stay hidden; a public holiday shows "Holiday"; an
	authoritative Attendance status wins; an approved leave shows "On Leave"; a past working
	day with nothing to show is "Absent"; today (not over yet) and future days are omitted."""
	if not in_employment:
		return None
	if holiday_weekly_off is True:
		return None
	if holiday_weekly_off is False and (is_past or is_today):
		return "Holiday"
	if att_status:
		return att_status
	if is_leave:
		return "On Leave"
	if is_past:
		return "Absent"
	return None


def _get_holiday_map(employee: str, from_date: str, to_date: str) -> dict[str, bool]:
	"""{date_iso: weekly_off(bool)} for the employee's holiday list within the range. A
	public holiday (weekly_off=0) wins if a date carries both a weekly-off and a public entry."""
	holiday_list = get_holiday_list_for_employee(employee, raise_exception=False)
	if not holiday_list:
		return {}
	rows = frappe.get_all(
		"Holiday",
		filters={"parent": holiday_list, "holiday_date": ["between", [from_date, to_date]]},
		fields=["holiday_date", "weekly_off"],
	)
	holiday_map: dict[str, bool] = {}
	for r in rows:
		iso = getdate(r.holiday_date).isoformat()
		if holiday_map.get(iso) is False:
			continue  # already a public holiday for this date -- keep it
		holiday_map[iso] = bool(r.weekly_off)
	return holiday_map


def _missing_punch_status(day: dict, status: str | None) -> str | None:
	"""A day with a check-in but no check-out is not Absent. While the session (18h from
	the shift start) is still open it is "Checked In"; after that it is a "Missing Punch".
	Only an Absent / no-status day is relabelled; Present, Half Day, leave etc. are kept."""
	if not day.get("in_time") or day.get("out_time") or status not in (None, "Absent"):
		return status
	anchor = get_datetime(day.get("shift_start") or day["in_time"])
	if (now_datetime() - anchor).total_seconds() <= SESSION_MAX_HOURS * 3600:
		return "Checked In"
	return "Missing Punch"


def _get_approved_leave_dates(employee: str, from_date: str, to_date: str) -> set[str]:
	"""Every date within [from_date, to_date] covered by an approved, submitted
	Leave Application for this employee (clipped to the requested range)."""
	leaves = frappe.get_all(
		"Leave Application",
		filters={
			"employee": employee,
			"status": "Approved",
			"docstatus": 1,
			"from_date": ["<=", to_date],
			"to_date": [">=", from_date],
		},
		fields=["from_date", "to_date"],
	)

	range_start, range_end = getdate(from_date), getdate(to_date)
	dates = set()
	for leave in leaves:
		day = max(getdate(leave.from_date), range_start)
		leave_end = min(getdate(leave.to_date), range_end)
		while day <= leave_end:
			dates.add(day.isoformat())
			day = add_days(day, 1)

	return dates


def _get_shift_grace_periods(shift_names: set[str]) -> dict[str, dict]:
	"""Each named Shift Type's late-entry/early-exit marking config, keyed by
	shift name -- batched so the per-day loop doesn't re-fetch per row."""
	if not shift_names:
		return {}
	return {
		st.name: st
		for st in frappe.get_all(
			"Shift Type",
			filters={"name": ["in", list(shift_names)]},
			fields=[
				"name",
				"enable_late_entry_marking",
				"late_entry_grace_period",
				"enable_early_exit_marking",
				"early_exit_grace_period",
			],
		)
	}


def _late_early_flags(day: dict, shift_grace: dict | None) -> tuple[bool, bool]:
	"""late_entry/early_exit for one timesheet day, using that day's Shift
	Type's own grace-period config -- the same rule Shift Type.process_auto_attendance
	uses, so the personal timesheet's badges agree with the Attendance record
	the shift's auto-attendance (if any) would produce. No shift assigned, or
	marking disabled on it, means no badge rather than a guessed buffer."""
	if not shift_grace:
		return False, False

	late_entry = bool(
		shift_grace.get("enable_late_entry_marking")
		and day.get("in_time")
		and day.get("shift_start")
		and day["in_time"] > day["shift_start"] + timedelta(minutes=cint(shift_grace.get("late_entry_grace_period")))
	)
	early_exit = bool(
		shift_grace.get("enable_early_exit_marking")
		and day.get("out_time")
		and day.get("shift_end")
		and day["out_time"] < day["shift_end"] - timedelta(minutes=cint(shift_grace.get("early_exit_grace_period")))
	)
	return late_entry, early_exit


TIMESHEET_SHIFT_BUFFER_MIN = 10
TIMESHEET_MAX_SHIFT_HOURS = 16


def _shift_length_hours(start_time, end_time) -> float:
	"""Hours between a Shift Type's start and end (overnight aware)."""
	if not (start_time and end_time):
		return 0.0
	# Time fields come back as timedelta.
	start = start_time.total_seconds() if hasattr(start_time, "total_seconds") else 0
	end = end_time.total_seconds() if hasattr(end_time, "total_seconds") else 0
	diff = (end - start) / 3600
	if diff <= 0:
		diff += 24  # overnight shift
	return round(diff, 2)


def _working_days(employee: str, from_date, to_date) -> int:
	"""Working days in the range = calendar days minus the employee's holidays.
	Falls back to Mon-Fri when no holiday list is configured."""
	total = (to_date - from_date).days + 1
	hl = get_holiday_list_for_employee(employee, raise_exception=False)
	if hl:
		holidays = frappe.db.count(
			"Holiday", {"parent": hl, "holiday_date": ["between", [from_date, to_date]]}
		)
		return max(0, total - holidays)
	weekdays, d = 0, from_date
	while d <= to_date:
		if d.weekday() < 5:
			weekdays += 1
		d = add_days(d, 1)
	return weekdays


# A punch within this many hours of the session's SHIFT START (falling back to
# the first punch when the log has no shift) belongs to that session, so an
# overnight shift's post-midnight check-out is linked to the previous day's
# check-in. A later punch starts a new session, so an incomplete session is
# auto-reset and can't block the next check-in.


def _session_date(sessions: dict, emp, when, shift_start=None):
	"""Return the attendance date (ISO str) a punch belongs to for `emp`.
	`sessions` is {emp: session anchor datetime}; feed punches in ascending time
	order per employee. The anchor is the shift start of the session's first punch
	(or that punch's time if it has no shift)."""
	anchor = sessions.get(emp)
	if anchor is None or (when - anchor).total_seconds() > SESSION_MAX_HOURS * 3600:
		sessions[emp] = anchor = shift_start or when
	return getdate(anchor).isoformat()


def _pair_checkins_by_employee_day(checkins: list[dict]) -> dict:
	"""Group check-ins (sorted by employee, then time) into per-employee, per-day
	rows: the FIRST punch of a day is the check-in and the LAST is the check-out
	(hours = last - first); in-between punches and the device IN/OUT flag are
	ignored. Returns {employee: [ {attendance_date, in_time, out_time,
	working_hours, shift_start, shift_end}, ... ]}."""
	by_key = {}
	sessions = {}

	def row_for(emp, when, shift_start=None):
		date_str = _session_date(sessions, emp, when, shift_start)
		key = (emp, date_str)
		return by_key.setdefault(
			key,
			{
				"attendance_date": date_str,
				"in_time": None,
				"out_time": None,
				"working_hours": None,
				"shift_start": None,
				"shift_end": None,
			},
		)

	for log in checkins:  # sorted by employee, then time asc
		emp = log["employee"]
		row = row_for(emp, log["time"], log.get("shift_start"))
		if row["in_time"] is None:
			row["in_time"] = log["time"]
			row["shift_start"] = log.get("shift_start")
			row["shift_end"] = log.get("shift_end")
		elif log["time"] > row["in_time"]:
			# later punch = running check-out (last one wins); hours = last - first
			row["out_time"] = log["time"]
			row["shift_end"] = log.get("shift_end")
			row["working_hours"] = round((log["time"] - row["in_time"]).total_seconds() / 3600, 2)

	out = {}
	for (emp, _date), row in by_key.items():
		out.setdefault(emp, []).append(row)
	return out


def _clip_days_to_range(days_by_emp: dict, from_date, to_date) -> dict:
	lo, hi = str(from_date), str(to_date)
	return {
		emp: [r for r in rows if lo <= r["attendance_date"] <= hi] for emp, rows in days_by_emp.items()
	}


@frappe.whitelist()
def get_timesheet_overview(
	from_date: str,
	to_date: str,
	scope: str = "all",
	start: int = 0,
	page_length: int = 10,
	department: str | None = None,
	search: str | None = None,
) -> dict:
	"""Per-employee attendance summary for the HR Timesheet dashboard: expected /
	worked / short / over hours and present / absent / leave / early-left /
	late-arrival counts, derived from check-ins (like the PWA timesheet)."""
	from_date, to_date = getdate(from_date), getdate(to_date)
	start, page_length = cint(start), cint(page_length) or 10

	emp_filters = {"status": "Active"}
	if department:
		emp_filters["department"] = department
	if search:
		emp_filters["employee_name"] = ["like", f"%{search}%"]
	if scope in ("my", "subordinates"):
		current = get_current_employee()
		if not current:
			return {"total": 0, "start": start, "page_length": page_length, "rows": []}
		emp_filters["reports_to" if scope == "subordinates" else "name"] = current

	total = frappe.db.count("Employee", emp_filters)
	employees = frappe.get_all(
		"Employee",
		filters=emp_filters,
		fields=["name", "employee_name", "designation", "image", "default_shift"],
		order_by="employee_name asc",
		start=start,
		page_length=page_length,
	)
	if not employees:
		return {"total": total, "start": start, "page_length": page_length, "rows": []}

	emp_ids = [e.name for e in employees]

	checkins = frappe.get_all(
		"Employee Checkin",
		filters={
			"employee": ["in", emp_ids],
			"time": ["between", [add_days(from_date, -1), f"{add_days(to_date, 1)} 23:59:59"]],
		},
		fields=["employee", "log_type", "time", "shift_start", "shift_end"],
		order_by="employee asc, time asc",
	)
	days_by_emp = _clip_days_to_range(_pair_checkins_by_employee_day(checkins), from_date, to_date)

	# Approved leave days overlapping the range, per employee.
	leave_days = {}
	for la in frappe.get_all(
		"Leave Application",
		filters={
			"employee": ["in", emp_ids],
			"status": "Approved",
			"docstatus": 1,
			"from_date": ["<=", to_date],
			"to_date": [">=", from_date],
		},
		fields=["employee", "from_date", "to_date", "total_leave_days"],
	):
		lo, hi = max(getdate(la.from_date), from_date), min(getdate(la.to_date), to_date)
		leave_days[la.employee] = leave_days.get(la.employee, 0) + ((hi - lo).days + 1)

	shift_hours = {
		st.name: _shift_length_hours(st.start_time, st.end_time)
		for st in frappe.get_all("Shift Type", fields=["name", "start_time", "end_time"])
	}
	buf = TIMESHEET_SHIFT_BUFFER_MIN

	rows = []
	for e in employees:
		day_rows = days_by_emp.get(e.name, [])
		worked = round(sum((r["working_hours"] or 0) for r in day_rows), 2)
		present = sum(1 for r in day_rows if r["in_time"])
		late = sum(
			1
			for r in day_rows
			if r["in_time"] and r["shift_start"] and (r["in_time"] - r["shift_start"]).total_seconds() / 60 > buf
		)
		early = sum(
			1 for r in day_rows if r["out_time"] and r["shift_end"] and r["out_time"] < r["shift_end"]
		)
		shift_h = shift_hours.get(e.default_shift) or 0
		working_days = _working_days(e.name, from_date, to_date)
		expected = round(shift_h * working_days, 2)
		leave_d = leave_days.get(e.name, 0)
		absent = max(0, working_days - present - leave_d)

		rows.append(
			{
				"employee": e.name,
				"employee_name": e.employee_name,
				"designation": e.designation,
				"image": e.image,
				"expected_hours": expected,
				"worked_hours": worked,
				"short_hours": round(max(0.0, expected - worked), 2),
				"over_hours": round(max(0.0, worked - expected), 2),
				"percent": round(min(100, worked / expected * 100)) if expected else 0,
				"present": present,
				"absent": absent,
				"leave": leave_d,
				"early_left": early,
				"late_arrival": late,
			}
		)

	return {"total": total, "start": start, "page_length": page_length, "rows": rows}


@frappe.whitelist()
def get_employee_checkin_history(from_date: str, to_date: str) -> list[dict]:
	"""Raw Employee Checkin logs for the current employee, grouped into one
	row per day (earliest IN, latest OUT) for the same day-card display as
	get_attendance_timesheet -- unlike that one, this has no `status` (no
	Attendance record involved) and computes working_hours directly from the
	two timestamps rather than reading it off a submitted Attendance doc.
	"""
	employee = get_current_employee()
	return _group_checkins_by_day(employee, from_date, to_date)


def _group_checkins_by_day(employee: str, from_date: str, to_date: str) -> list[dict]:
	logs = frappe.get_all(
		"Employee Checkin",
		# pad by a day each side so a session spilling over midnight is grouped whole
		filters={
			"employee": employee,
			"time": ["between", [add_days(from_date, -1), f"{add_days(to_date, 1)} 23:59:59"]],
		},
		fields=["log_type", "time", "shift", "shift_start", "shift_end", "latitude", "longitude", "device_id"],
		order_by="time asc",
	)

	def _row(date_str):
		return days.setdefault(
			date_str,
			{
				"attendance_date": date_str,
				"in_time": None,
				"out_time": None,
				"working_hours": None,
				"shift": None,
				"shift_start": None,
				"shift_end": None,
				"in_latitude": None,
				"in_longitude": None,
				"in_device_id": None,
				"out_latitude": None,
				"out_longitude": None,
				"out_device_id": None,
			},
		)

	# Per HR policy: the FIRST punch of the day is the check-in and the LAST punch
	# is the check-out; any punches in between are extra check-ins that don't move
	# the summary. Hours = last - first. The device's IN/OUT flag is deliberately
	# IGNORED -- it is unreliable (a re-check-in was being read as a check-out, so
	# a real end-of-day punch was dropped). A single punch leaves check-out empty.
	# Overnight shifts: punches within SESSION_MAX_HOURS of the first punch belong to
	# that session, so a post-midnight check-out stays with the previous day.
	days = {}
	sessions = {}
	for log in logs:  # ordered by time asc
		row = _row(_session_date(sessions, "me", log.time, log.shift_start))
		if row["in_time"] is None:
			row["in_time"] = log.time
			row["shift"] = log.shift
			row["shift_start"] = log.shift_start
			row["in_latitude"] = log.latitude
			row["in_longitude"] = log.longitude
			row["in_device_id"] = log.device_id
		elif log.time > row["in_time"]:
			# a later punch is the running check-out (last one wins)
			row["out_time"] = log.time
			row["shift_end"] = log.shift_end
			row["out_latitude"] = log.latitude
			row["out_longitude"] = log.longitude
			row["out_device_id"] = log.device_id
			row["working_hours"] = round((log.time - row["in_time"]).total_seconds() / 3600, 2)

	rows = [r for r in days.values() if str(from_date) <= r["attendance_date"] <= str(to_date)]
	rows.sort(key=lambda r: r["attendance_date"], reverse=True)
	return rows


def get_holidays_for_calendar(employee: str, from_date: str, to_date: str) -> list[str]:
	if holiday_list := get_holiday_list_for_employee(employee, raise_exception=False):
		return frappe.get_all(
			"Holiday",
			filters={"parent": holiday_list, "holiday_date": ["between", [from_date, to_date]]},
			pluck="holiday_date",
		)

	return []


@frappe.whitelist()
def get_shift_requests(
	employee: str,
	approver_id: str | None = None,
	for_approval: bool = False,
	limit: int | None = None,
) -> list[dict]:
	filters = get_filters("Shift Request", employee, approver_id, for_approval)
	fields = [
		"name",
		"employee",
		"employee_name",
		"shift_type",
		"from_date",
		"to_date",
		"status",
		"approver",
		"docstatus",
		"creation",
	]

	if workflow_state_field := get_workflow_state_field("Shift Request"):
		fields.append(workflow_state_field)

	shift_requests = frappe.get_list(
		"Shift Request",
		fields=fields,
		filters=filters,
		order_by="creation desc",
		limit=limit,
	)

	if workflow_state_field:
		for application in shift_requests:
			application["workflow_state_field"] = workflow_state_field

	return shift_requests


@frappe.whitelist()
def get_attendance_requests(
	employee: str,
	for_approval: bool = False,
	limit: int | None = None,
) -> list[dict]:
	filters = get_filters("Attendance Request", employee, None, for_approval)
	fields = [
		"name",
		"reason",
		"employee",
		"employee_name",
		"from_date",
		"to_date",
		"include_holidays",
		"shift",
		"docstatus",
		"creation",
	]

	if workflow_state_field := get_workflow_state_field("Attendance Request"):
		fields.append(workflow_state_field)

	attendance_requests = frappe.get_list(
		"Attendance Request",
		fields=fields,
		filters=filters,
		order_by="creation desc",
		limit=limit,
	)

	if workflow_state_field:
		for application in attendance_requests:
			application["workflow_state_field"] = workflow_state_field

	return attendance_requests


@frappe.whitelist()
def get_expense_requests(
	employee: str,
	approver_id: str | None = None,
	for_approval: bool = False,
	limit: int | None = None,
) -> list[dict]:
	filters = get_filters("Expense Request", employee, approver_id, for_approval)
	fields = [
		"name",
		"employee",
		"employee_name",
		"expense_type",
		"amount",
		"currency",
		"reason",
		"docstatus",
		"creation",
	]

	if workflow_state_field := get_workflow_state_field("Expense Request"):
		fields.append(workflow_state_field)

	expense_requests = frappe.get_list(
		"Expense Request",
		fields=fields,
		filters=filters,
		order_by="creation desc",
		limit=limit,
	)

	if workflow_state_field:
		for request in expense_requests:
			request["workflow_state_field"] = workflow_state_field

	return expense_requests


def get_filters(
	doctype: str,
	employee: str,
	approver_id: str | None = None,
	for_approval: bool = False,
) -> dict:
	filters = frappe._dict()
	if for_approval:
		filters.docstatus = 0
		filters.employee = ("!=", employee)

		if workflow := get_workflow(doctype):
			allowed_states = get_allowed_states_for_workflow(workflow, approver_id)
			filters[workflow.workflow_state_field] = ("in", allowed_states)
		elif doctype != "Attendance Request":
			approver_field_map = {
				"Shift Request": "approver",
				"Leave Application": "leave_approver",
				"Expense Claim": "expense_approver",
			}
			filters.status = "Pending" if doctype == "Leave Application" else "Draft"
			if approver_id:
				filters[approver_field_map[doctype]] = approver_id
	else:
		filters.docstatus = ("!=", 2)
		filters.employee = employee

	return filters


@frappe.whitelist()
def get_shift_request_approvers(employee: str) -> str | list[str]:
	frappe.has_permission("Employee", "read", employee, throw=True)

	shift_request_approver, department = frappe.get_cached_value(
		"Employee",
		employee,
		["shift_request_approver", "department"],
	)

	department_approvers = []
	if department:
		frappe.has_permission("Department", "read", department, throw=True)
		department_approvers = get_department_approvers(department, "shift_request_approver")
		if not shift_request_approver:
			shift_request_approver = frappe.db.get_value(
				"Department Approver",
				{"parent": department, "parentfield": "shift_request_approver", "idx": 1},
				"approver",
			)

	shift_request_approver_name = frappe.db.get_value("User", shift_request_approver, "full_name", cache=True)

	if shift_request_approver and shift_request_approver not in [
		approver.name for approver in department_approvers
	]:
		department_approvers.insert(
			0, {"name": shift_request_approver, "full_name": shift_request_approver_name}
		)

	return department_approvers


@frappe.whitelist()
def get_shifts() -> list[dict[str, str]]:
	employee = get_current_employee()
	ShiftAssignment = frappe.qb.DocType("Shift Assignment")
	ShiftType = frappe.qb.DocType("Shift Type")
	return (
		frappe.qb.from_(ShiftAssignment)
		.join(ShiftType)
		.on(ShiftAssignment.shift_type == ShiftType.name)
		.select(
			ShiftAssignment.name,
			ShiftAssignment.shift_type,
			ShiftAssignment.start_date,
			ShiftAssignment.end_date,
			ShiftType.start_time,
			ShiftType.end_time,
		)
		.where(
			(ShiftAssignment.employee == employee)
			& (ShiftAssignment.status == "Active")
			& (ShiftAssignment.docstatus == 1)
		)
		.orderby(ShiftAssignment.start_date, order=Order.asc)
	).run(as_dict=True)


# Leaves and Holidays
@frappe.whitelist()
def get_leave_applications(
	employee: str,
	approver_id: str | None = None,
	for_approval: bool = False,
	limit: int | None = None,
) -> list[dict]:
	filters = get_filters("Leave Application", employee, approver_id, for_approval)
	fields = [
		"name",
		"posting_date",
		"employee",
		"employee_name",
		"leave_type",
		"status",
		"from_date",
		"to_date",
		"half_day",
		"half_day_date",
		"description",
		"total_leave_days",
		"leave_balance",
		"leave_approver",
		"posting_date",
		"creation",
	]

	if workflow_state_field := get_workflow_state_field("Leave Application"):
		fields.append(workflow_state_field)

	applications = frappe.get_list(
		"Leave Application",
		fields=fields,
		filters=filters,
		order_by="posting_date desc",
		limit=limit,
	)

	if workflow_state_field:
		for application in applications:
			application["workflow_state_field"] = workflow_state_field

	return applications


@frappe.whitelist()
def withdraw_draft_request(doctype: str, name: str) -> str:
	"""Self-service withdraw of an employee's own *unapproved* request.

	The `status` field on Leave Application is permlevel-1 (only HR / Leave
	Approver / Team Lead may write it), so the PWA's old
	`frappe.client.set_value(status="Cancelled")` was silently dropped for the
	owner -- the save succeeded but the field reverted, leaving the leave stuck at
	"Pending". This verifies the caller owns the draft and then cancels it with
	elevated permission. It can only ever set the status to "Cancelled" (never
	"Approved"/"Rejected") on the user's own docstatus=0 draft, so it grants an
	employee nothing they shouldn't have. No ledger entry -- the draft was never
	submitted.
	"""
	if doctype not in ("Leave Application", "Attendance Request"):
		frappe.throw(_("{0} cannot be withdrawn this way.").format(doctype))

	doc = frappe.get_doc(doctype, name)
	if doc.owner != frappe.session.user:
		frappe.throw(_("You can only withdraw your own request."), frappe.PermissionError)
	if doc.docstatus != 0:
		frappe.throw(_("Only a pending (unapproved) request can be withdrawn."))
	if doc.status == "Cancelled":
		return "Cancelled"

	doc.db_set("status", "Cancelled")
	if hasattr(doc, "publish_update"):
		doc.publish_update()
	return "Cancelled"


@frappe.whitelist()
def get_leave_balance_map() -> dict[str, dict[str, float]]:
	"""
	Returns a map of leave type and balance details like:
	{
	        'Casual Leave': {'allocated_leaves': 10.0, 'balance_leaves': 5.0},
	        'Earned Leave': {'allocated_leaves': 3.0, 'balance_leaves': 3.0},
	}
	"""
	from hrms.hr.doctype.leave_application.leave_application import get_leave_details

	employee = get_current_employee()

	date = getdate()
	leave_map = {}

	leave_details = get_leave_details(employee, date)
	allocation = leave_details["leave_allocation"]

	# An employee can hold an allocation for a leave type they can't yet apply for:
	# Leave Type.applicable_after gates application by service length (calendar days
	# since joining — see Leave Application.validate_applicable_after). We surface
	# that here so the PWA can show such a type as "locked until <date>" instead of
	# as a usable balance, and keep it out of the apply dropdown.
	date_of_joining = frappe.db.get_value("Employee", employee, "date_of_joining")

	for leave_type, details in allocation.items():
		entry = {
			"allocated_leaves": details.get("total_leaves"),
			"balance_leaves": details.get("remaining_leaves"),
			"eligible": True,
			"eligible_from": None,
		}

		applicable_after = cint(frappe.db.get_value("Leave Type", leave_type, "applicable_after"))
		if applicable_after > 0 and date_of_joining:
			eligible_from = add_days(getdate(date_of_joining), applicable_after)
			if date < eligible_from:
				entry["eligible"] = False
				entry["eligible_from"] = str(eligible_from)

		leave_map[leave_type] = entry

	return leave_map


@frappe.whitelist()
def get_holidays_for_employee(employee: str) -> list[dict]:
	holiday_list = get_holiday_list_for_employee(employee, raise_exception=False)
	if not holiday_list:
		return []

	frappe.has_permission("Holiday List", "read", holiday_list, throw=True)

	Holiday = frappe.qb.DocType("Holiday")
	holidays = (
		frappe.qb.from_(Holiday)
		.select(Holiday.name, Holiday.holiday_date, Holiday.description)
		.where((Holiday.parent == holiday_list) & (Holiday.weekly_off == 0))
		.orderby(Holiday.holiday_date, order=Order.asc)
	).run(as_dict=True)

	for holiday in holidays:
		holiday["description"] = strip_html(holiday["description"] or "").strip()

	return holidays


@frappe.whitelist()
def get_leave_approval_details(employee: str) -> dict:
	frappe.has_permission("Employee", "read", employee, throw=True)
	leave_approver, department = frappe.get_cached_value(
		"Employee",
		employee,
		["leave_approver", "department"],
	)

	if not leave_approver and department:
		frappe.has_permission("Department", "read", department, throw=True)
		leave_approver = frappe.db.get_value(
			"Department Approver",
			{"parent": department, "parentfield": "leave_approvers", "idx": 1},
			"approver",
		)

	leave_approver_name = frappe.db.get_value("User", leave_approver, "full_name", cache=True)
	department_approvers = get_department_approvers(department, "leave_approvers")

	if leave_approver and leave_approver not in [approver.name for approver in department_approvers]:
		department_approvers.append({"name": leave_approver, "full_name": leave_approver_name})

	return dict(
		leave_approver=leave_approver,
		leave_approver_name=leave_approver_name,
		department_approvers=department_approvers,
		is_mandatory=frappe.db.get_single_value(
			"HR Settings", "leave_approver_mandatory_in_leave_application"
		),
	)


def get_department_approvers(department: str, parentfield: str) -> list[str]:
	if not department:
		return []

	department_details = frappe.db.get_value("Department", department, ["lft", "rgt"], as_dict=True)
	departments = frappe.get_all(
		"Department",
		filters={
			"lft": ("<=", department_details.lft),
			"rgt": (">=", department_details.rgt),
			"disabled": 0,
		},
		pluck="name",
	)

	Approver = frappe.qb.DocType("Department Approver")
	User = frappe.qb.DocType("User")
	department_approvers = (
		frappe.qb.from_(User)
		.join(Approver)
		.on(Approver.approver == User.name)
		.select(User.name.as_("name"), User.full_name.as_("full_name"))
		.where((Approver.parent.isin(departments)) & (Approver.parentfield == parentfield))
	).run(as_dict=True)

	return department_approvers


@frappe.whitelist()
def get_leave_types(employee: str, date: str) -> list:
	from hrms.hr.doctype.leave_application.leave_application import get_leave_details

	date = date or getdate()

	# Get leave details validate leave access internally
	leave_details = get_leave_details(employee, date)
	leave_types = list(leave_details["leave_allocation"].keys()) + leave_details["lwps"]

	return leave_types


# Expense Claims
@frappe.whitelist()
def get_expense_claims(
	employee: str,
	approver_id: str | None = None,
	for_approval: bool = False,
	limit: int | None = None,
) -> list[dict]:
	filters = get_filters("Expense Claim", employee, approver_id, for_approval)
	fields = [
		"`tabExpense Claim`.name",
		"`tabExpense Claim`.posting_date",
		"`tabExpense Claim`.employee",
		"`tabExpense Claim`.employee_name",
		"`tabExpense Claim`.currency",
		"`tabExpense Claim`.approval_status",
		"`tabExpense Claim`.status",
		"`tabExpense Claim`.expense_approver",
		"`tabExpense Claim`.total_claimed_amount",
		"`tabExpense Claim`.posting_date",
		"`tabExpense Claim`.company",
		"`tabExpense Claim`.creation",
		"`tabExpense Claim Detail`.expense_type",
		{"COUNT": "`tabExpense Claim Detail`.expense_type", "as": "total_expenses"},
	]

	if workflow_state_field := get_workflow_state_field("Expense Claim"):
		fields.append(workflow_state_field)

	claims = frappe.get_list(
		"Expense Claim",
		fields=fields,
		filters=filters,
		order_by="`tabExpense Claim`.posting_date desc",
		group_by="`tabExpense Claim`.name",
		limit=limit,
	)

	if workflow_state_field:
		for claim in claims:
			claim["workflow_state_field"] = workflow_state_field

	return claims


@frappe.whitelist()
def get_expense_claim_summary() -> dict:
	employee = get_current_employee()

	from frappe.query_builder.functions import Sum

	Claim = frappe.qb.DocType("Expense Claim")

	pending_claims_case = (
		frappe.qb.terms.Case().when(Claim.approval_status == "Draft", Claim.total_claimed_amount).else_(0)
	)
	sum_pending_claims = Sum(pending_claims_case).as_("total_pending_amount")

	approved_claims_case = (
		frappe.qb.terms.Case()
		.when(Claim.approval_status == "Approved", Claim.total_sanctioned_amount)
		.else_(0)
	)
	sum_approved_claims = Sum(approved_claims_case).as_("total_approved_amount")

	approved_total_claimed_case = (
		frappe.qb.terms.Case().when(Claim.approval_status == "Approved", Claim.total_claimed_amount).else_(0)
	)
	sum_approved_total_claimed = Sum(approved_total_claimed_case).as_("total_claimed_in_approved")

	rejected_claims_case = (
		frappe.qb.terms.Case().when(Claim.approval_status == "Rejected", Claim.total_claimed_amount).else_(0)
	)
	sum_rejected_claims = Sum(rejected_claims_case).as_("total_rejected_amount")

	summary = (
		frappe.qb.from_(Claim)
		.select(
			sum_pending_claims,
			sum_approved_claims,
			sum_rejected_claims,
			sum_approved_total_claimed,
			Claim.company,
		)
		.where((Claim.docstatus != 2) & (Claim.employee == employee))
	).run(as_dict=True)[0]

	currency = frappe.db.get_value("Company", summary.company, "default_currency")
	summary["currency"] = currency

	return summary


@frappe.whitelist()
def get_expense_type_description(expense_type: str) -> str:
	return frappe.db.get_value("Expense Claim Type", expense_type, "description")


@frappe.whitelist()
def get_expense_claim_types() -> list[dict]:
	ClaimType = frappe.qb.DocType("Expense Claim Type")

	return (frappe.qb.from_(ClaimType).select(ClaimType.name, ClaimType.description)).run(as_dict=True)


@frappe.whitelist()
def get_expense_approval_details(employee: str) -> dict:
	frappe.has_permission("Employee", "read", employee, throw=True)
	expense_approver, department = frappe.get_cached_value(
		"Employee",
		employee,
		["expense_approver", "department"],
	)

	if not expense_approver and department:
		frappe.has_permission("Department", "read", department, throw=True)
		expense_approver = frappe.db.get_value(
			"Department Approver",
			{"parent": department, "parentfield": "expense_approvers", "idx": 1},
			"approver",
		)

	expense_approver_name = frappe.db.get_value("User", expense_approver, "full_name", cache=True)
	department_approvers = get_department_approvers(department, "expense_approvers")

	if expense_approver and expense_approver not in [approver.name for approver in department_approvers]:
		department_approvers.append({"name": expense_approver, "full_name": expense_approver_name})

	return dict(
		expense_approver=expense_approver,
		expense_approver_name=expense_approver_name,
		department_approvers=department_approvers,
		is_mandatory=frappe.db.get_single_value("HR Settings", "expense_approver_mandatory_in_expense_claim"),
	)


# Employee Advance
@frappe.whitelist()
def get_employee_advance_balance() -> list[dict]:
	employee = get_current_employee()
	Advance = frappe.qb.DocType("Employee Advance")

	advances = (
		frappe.qb.from_(Advance)
		.select(
			Advance.name,
			Advance.employee,
			Advance.status,
			Advance.purpose,
			Advance.paid_amount,
			(Advance.paid_amount - (Advance.claimed_amount + Advance.return_amount)).as_("balance_amount"),
			Advance.posting_date,
			Advance.currency,
		)
		.where(
			(Advance.docstatus == 1)
			& (Advance.paid_amount)
			& (Advance.employee == employee)
			# don't need claimed & returned advances, only partly or completely paid ones
			& (Advance.status.isin(["Paid", "Partially Paid", "Unpaid"]))
		)
		.orderby(Advance.posting_date, order=Order.desc)
	).run(as_dict=True)

	return advances


# Company
@frappe.whitelist()
def get_company_currencies() -> dict:
	Company = frappe.qb.DocType("Company")
	Currency = frappe.qb.DocType("Currency")

	query = (
		frappe.qb.from_(Company)
		.join(Currency)
		.on(Company.default_currency == Currency.name)
		.select(
			Company.name,
			Company.default_currency,
			Currency.name.as_("currency"),
			Currency.symbol.as_("symbol"),
		)
	)

	companies = query.run(as_dict=True)
	return {company.name: (company.default_currency, company.symbol) for company in companies}


@frappe.whitelist()
def get_currency_symbols() -> dict:
	Currency = frappe.qb.DocType("Currency")

	currencies = (frappe.qb.from_(Currency).select(Currency.name, Currency.symbol)).run(as_dict=True)

	return {currency.name: currency.symbol or currency.name for currency in currencies}


@frappe.whitelist()
def get_company_cost_center_and_expense_account(company: str) -> dict:
	frappe.has_permission("Company", "read", company, throw=True)
	return frappe.db.get_value(
		"Company", company, ["cost_center", "default_expense_claim_payable_account"], as_dict=True
	)


# Form View APIs
@frappe.whitelist()
def get_doctype_fields(doctype: str) -> list[dict]:
	fields = frappe.get_meta(doctype).fields
	return [
		field
		for field in fields
		if field.fieldtype in SUPPORTED_FIELD_TYPES and field.fieldname != "amended_from"
	]


@frappe.whitelist()
def get_doctype_states(doctype: str) -> dict:
	states = frappe.get_meta(doctype).states
	return {state.title: state.color.lower() for state in states}


# File
@frappe.whitelist()
def get_attachments(dt: str, dn: str):
	return frappe.get_list(
		"File",
		fields=["name", "file_name", "file_url", "is_private"],
		filters={"attached_to_name": str(dn), "attached_to_doctype": dt},
	)


@frappe.whitelist()
def upload_base64_file(
	content: str, filename: str, dt: str | None = None, dn: str | None = None, fieldname: str | None = None
):
	import base64
	import io
	from mimetypes import guess_type

	from PIL import Image, ImageOps

	from frappe.handler import ALLOWED_MIMETYPES

	decoded_content = base64.b64decode(content)
	content_type = guess_type(filename)[0]
	if content_type not in ALLOWED_MIMETYPES:
		frappe.throw(_("You can only upload JPG, PNG, PDF, TXT or Microsoft documents."))

	if content_type.startswith("image/jpeg"):
		# transpose the image according to the orientation tag, and remove the orientation data
		with Image.open(io.BytesIO(decoded_content)) as image:
			transpose_img = ImageOps.exif_transpose(image)
			# convert the image back to bytes
			file_content = io.BytesIO()
			transpose_img.save(file_content, format="JPEG")
			file_content = file_content.getvalue()
	else:
		file_content = decoded_content

	frappe.has_permission(dt, "write", dn, throw=True)

	return frappe.get_doc(
		{
			"doctype": "File",
			"attached_to_doctype": dt,
			"attached_to_name": dn,
			"attached_to_field": fieldname,
			"folder": "Home",
			"file_name": filename,
			"content": file_content,
			"is_private": 1,
		}
	).insert()


@frappe.whitelist()
def delete_attachment(filename: str):
	attached_to_doctype, attached_to_name = frappe.db.get_value(
		"File", filename, ["attached_to_doctype", "attached_to_name"]
	)
	if attached_to_doctype and attached_to_name:
		frappe.has_permission(attached_to_doctype, "write", attached_to_name, throw=True)
	frappe.delete_doc("File", filename)


@frappe.whitelist()
def _download_pdf(doctype: str, docname: str) -> str:
	import base64

	from frappe.utils.print_format import download_pdf

	default_print_format = frappe.get_meta(doctype).default_print_format or "Standard"

	try:
		download_pdf(doctype, docname, format=default_print_format)
	except Exception as e:
		frappe.throw(_("Failed to download PDF: {0}").format(str(e)))

	base64content = base64.b64encode(frappe.local.response.filecontent)
	content_type = frappe.local.response.type

	return f"data:{content_type};base64," + base64content.decode("utf-8")


# Workflow
@frappe.whitelist()
def get_workflow(doctype: str) -> dict:
	workflow = get_workflow_name(doctype)
	if not workflow:
		return frappe._dict()
	return frappe.get_doc("Workflow", workflow)


def get_workflow_state_field(doctype: str) -> str | None:
	workflow_name = get_workflow_name(doctype)
	if not workflow_name:
		return None

	override_status, workflow_state_field = frappe.db.get_value(
		"Workflow",
		workflow_name,
		["override_status", "workflow_state_field"],
	)
	# NOTE: checkbox labelled 'Don't Override Status' is named override_status hence the inverted logic
	if not override_status:
		return workflow_state_field
	return None


def get_allowed_states_for_workflow(workflow: dict, user_id: str) -> list[str]:
	user_roles = frappe.get_roles(user_id)
	return [transition.state for transition in workflow.transitions if transition.allowed in user_roles]


# Permissions
@frappe.whitelist()
def get_permitted_fields_for_write(doctype: str) -> list[str]:
	return get_permitted_fields(doctype, permission_type="write")


# Team leave export (PWA Leaves page: a manager exports their direct reports'
# approved leaves for a chosen month as CSV).
def _session_employee() -> str | None:
	return frappe.db.get_value("Employee", {"user_id": frappe.session.user, "status": "Active"}, "name")


def _direct_reports(manager: str) -> list[str]:
	return frappe.get_all("Employee", filters={"reports_to": manager}, pluck="name")


def _team_approved_leaves(manager: str, month: str) -> list[dict]:
	"""Approved leaves of `manager`'s DIRECT reports that overlap `month` (format
	'YYYY-MM'), ordered by employee then start date. Rows carry the fields the
	CSV export needs."""
	from frappe.utils import get_first_day, get_last_day

	reports = _direct_reports(manager)
	if not reports:
		return []
	start = get_first_day(month + "-01")
	end = get_last_day(start)
	return frappe.get_all(
		"Leave Application",
		filters={
			"employee": ["in", reports],
			"status": "Approved",
			"docstatus": 1,
			"from_date": ["<=", end],
			"to_date": [">=", start],
		},
		fields=["employee_name", "leave_type", "from_date", "to_date", "total_leave_days", "description"],
		order_by="employee_name asc, from_date asc",
	)


@frappe.whitelist()
def has_subordinates() -> bool:
	"""True if the current user is a reporting manager (has at least one direct
	report). Used to show the Export button on the Leaves page only to managers."""
	emp = _session_employee()
	return bool(emp and _direct_reports(emp))


@frappe.whitelist()
def get_team_leaves_for_export(month: str) -> list[dict]:
	"""The caller's direct reports' Approved leaves overlapping `month` ('YYYY-MM'),
	as rows for the Leaves-page CSV export. Runs under the caller's permissions."""
	emp = _session_employee()
	return _team_approved_leaves(emp, month) if emp else []


# ---------------------------------------------------------------------------
# Unified approvals inbox (People makeover) — Leave + WFH for a manager's
# direct reports. Extensible to expense/punch later. See also bulk_wfh_decision.
# ---------------------------------------------------------------------------


def _is_hr() -> bool:
	return bool({"HR Manager", "HR User"} & set(frappe.get_roles()))


def _approval_detail(frm, to, days=None) -> str:
	from frappe.utils import formatdate

	if str(frm) == str(to):
		base = formatdate(frm, "d MMM")
	else:
		base = f"{formatdate(frm, 'd MMM')} – {formatdate(to, 'd MMM')}"
	if days:
		n = float(days)
		base += f" · {n:g} day" + ("s" if n != 1 else "")
	return base


def _punch_time_label(punch_time) -> str:
	"""A '9:00 AM' label from a Time value ('HH:MM:SS', timedelta, or time);
	'' when it can't be parsed."""
	if not punch_time:
		return ""
	try:
		from frappe.utils import get_time

		return get_time(punch_time).strftime("%-I:%M %p")
	except Exception:
		return str(punch_time)


# Attendance Requests the makeover approves: Work From Home and Missed Punch
# (punch requests, custom_is_punch_request=1, carry reason "Missed Punch"). Other
# reasons (e.g. On Duty) stay out of the makeover inbox as before.
_ATTENDANCE_REQUEST_REASONS = ("Work From Home", "Missed Punch")
_ATTENDANCE_REQUEST_FIELDS = [
	"name",
	"employee_name",
	"from_date",
	"to_date",
	"custom_is_punch_request",
	"custom_log_type",
	"custom_punch_time",
]


def _attendance_request_row(w) -> dict:
	"""The approvals-inbox {type, title, detail} for an Attendance Request. A punch
	request reads as 'Missed punch' with its log type, day and punch time; anything
	else is a Work-from-home request."""
	if w.get("custom_is_punch_request"):
		log = w.get("custom_log_type") or "Punch"
		detail = f"{log} · {_approval_detail(w.from_date, w.from_date)}"
		when = _punch_time_label(w.get("custom_punch_time"))
		if when:
			detail += f" · {when}"
		return {"type": "Missed punch", "title": "Missed punch", "detail": detail}
	return {
		"type": "Work from home",
		"title": "Work from home",
		"detail": _approval_detail(w.from_date, w.to_date),
	}


def _pending_approval_rows(reports: list[str]) -> list[dict]:
	rows = []
	for l in frappe.get_all(
		"Leave Application",
		filters={"employee": ["in", reports], "status": "Pending", "docstatus": 0},
		fields=["name", "employee_name", "leave_type", "from_date", "to_date", "total_leave_days"],
	):
		rows.append(
			{
				"id": l.name,
				"doctype": "Leave Application",
				"type": "Leave",
				"employee_name": l.employee_name,
				"title": l.leave_type,
				"detail": _approval_detail(l.from_date, l.to_date, l.total_leave_days),
				"date": str(l.from_date),
			}
		)
	for w in frappe.get_all(
		"Attendance Request",
		filters={
			"employee": ["in", reports],
			"reason": ["in", _ATTENDANCE_REQUEST_REASONS],
			"status": "Pending",
			"docstatus": 0,
		},
		fields=_ATTENDANCE_REQUEST_FIELDS,
	):
		rows.append(
			{
				"id": w.name,
				"doctype": "Attendance Request",
				"employee_name": w.employee_name,
				"date": str(w.from_date),
				**_attendance_request_row(w),
			}
		)
	rows.sort(key=lambda r: r["date"])
	return rows


@frappe.whitelist()
def get_pending_approvals() -> list[dict]:
	"""Pending Leave + WFH requests of the caller's DIRECT reports, as inbox rows.
	Returns [] for a non-manager. Each row: {id, doctype, type, employee_name,
	title, detail, date}."""
	emp = _session_employee()
	if not emp:
		return []
	reports = _direct_reports(emp)
	if not reports:
		return []
	return _pending_approval_rows(reports)


_DECIDED_STATUSES = ("Approved", "Rejected")


def _decided_approval_rows(reports: list[str], limit: int) -> list[dict]:
	"""Approved/Rejected Leave + WFH requests of `reports`, newest-decided first,
	capped at `limit`. Mirrors _pending_approval_rows but carries `status` and
	`decided_on` (the last-modified time, which is when the decision landed)."""
	rows = []
	for l in frappe.get_all(
		"Leave Application",
		filters={"employee": ["in", reports], "status": ["in", _DECIDED_STATUSES]},
		fields=["name", "employee_name", "leave_type", "from_date", "to_date", "total_leave_days", "status", "modified"],
		order_by="modified desc",
		limit=limit,
	):
		rows.append(
			{
				"id": l.name,
				"doctype": "Leave Application",
				"type": "Leave",
				"employee_name": l.employee_name,
				"title": l.leave_type,
				"detail": _approval_detail(l.from_date, l.to_date, l.total_leave_days),
				"date": str(l.from_date),
				"status": l.status,
				"decided_on": str(l.modified),
			}
		)
	for w in frappe.get_all(
		"Attendance Request",
		filters={
			"employee": ["in", reports],
			"reason": ["in", _ATTENDANCE_REQUEST_REASONS],
			"status": ["in", _DECIDED_STATUSES],
		},
		fields=[*_ATTENDANCE_REQUEST_FIELDS, "status", "modified"],
		order_by="modified desc",
		limit=limit,
	):
		rows.append(
			{
				"id": w.name,
				"doctype": "Attendance Request",
				"employee_name": w.employee_name,
				"date": str(w.from_date),
				"status": w.status,
				"decided_on": str(w.modified),
				**_attendance_request_row(w),
			}
		)
	# Each doctype is already newest-first; merge them and re-cap so the combined
	# list is a true "most recent `limit` decisions" across both types.
	rows.sort(key=lambda r: r["decided_on"], reverse=True)
	return rows[:limit]


@frappe.whitelist()
def get_decided_approvals(limit: int = 50) -> list[dict]:
	"""Already-decided (Approved/Rejected) Leave + WFH requests of the caller's
	DIRECT reports, newest-decided first — the manager's approvals history.
	Returns [] for a non-manager. Each row is a pending-inbox row plus `status`
	and `decided_on`. `limit` is clamped to 1..500 (default 50). The UI pages by
	growing this limit (see useDecidedApprovals), so the cap bounds how deep the
	manager's decided history is reachable."""
	emp = _session_employee()
	if not emp:
		return []
	reports = _direct_reports(emp)
	if not reports:
		return []
	try:
		limit = max(1, min(int(limit), 500))
	except (TypeError, ValueError):
		limit = 50
	return _decided_approval_rows(reports, limit)


def _decide_leave(name: str, decision: str):
	doc = frappe.get_doc("Leave Application", name)
	if doc.status != "Pending":
		frappe.throw(_("This request has already been decided."))
	doc.flags.ignore_permissions = True
	if decision == "Approved":
		doc.status = "Approved"
		doc.save()
		doc.submit()
	else:
		doc.db_set("status", "Rejected")


@frappe.whitelist()
def bulk_decision(items: str, decision: str) -> dict:
	"""Approve or reject several inbox items at once. `items` is JSON
	[{"doctype", "name"}]; `decision` is "approve"/"reject". Each item is decided
	independently (per-item commit/rollback) and the caller must be the request
	owner's direct manager or HR. Returns {"done": [...], "failed": [{name, error}]}."""
	item_list = frappe.parse_json(items) if isinstance(items, str) else items
	if not isinstance(item_list, (list, tuple)):
		frappe.throw(_("Invalid request list"))
	normalized = {"approve": "Approved", "reject": "Rejected"}.get(decision, decision)
	if normalized not in ("Approved", "Rejected"):
		frappe.throw(_("Invalid decision: {0}").format(decision))

	emp = _session_employee()
	reports = set(_direct_reports(emp)) if emp else set()
	hr = _is_hr()

	done, failed = [], []
	for it in item_list:
		name = (it or {}).get("name")
		dt = (it or {}).get("doctype")
		try:
			owner = frappe.db.get_value(dt, name, "employee") if dt and name else None
			if owner not in reports and not hr:
				frappe.throw(_("You are not an approver for this request."), frappe.PermissionError)
			if dt == "Leave Application":
				_decide_leave(name, normalized)
			elif dt == "Attendance Request":
				from hrms.hr.doctype.attendance_request.attendance_request import set_wfh_decision

				set_wfh_decision(name, normalized)
			else:
				frappe.throw(_("Unsupported request type: {0}").format(dt))
			frappe.db.commit()  # keep each decision independent of later failures
			done.append(name)
		except Exception as e:
			frappe.db.rollback()
			failed.append({"name": name, "error": _humanize_decision_error(e)})
	return {"done": done, "failed": failed}


def _humanize_decision_error(exc) -> str:
	"""Turn a raw decision failure into one plain sentence the manager can act on.

	The worst offender: approving a WFH for a day the employee is already On Leave
	fails deep in core Attendance Request validation, which raises via
	msgprint(as_table=True) — so str(exc) is an unreadable row-list repr like
	``[['Date','Reason','Action'],['02 Dec 2026','On Leave','Skip']]``. Map the
	known reasons to real sentences; strip HTML; fall back to a safe generic for
	anything else structured."""
	import re

	raw = str(getattr(exc, "message", None) or exc or "").strip()
	if "On Leave" in raw:
		return _("The employee is already on approved leave that day, so this can't be approved.")
	if "Holiday" in raw:
		return _("That day is a holiday, so there's no attendance to record.")
	if "status unchanged" in raw:
		return _("Attendance is already recorded for that day.")
	# Strip any HTML a Frappe message may carry, then collapse whitespace.
	text = re.sub(r"<[^>]+>", " ", raw)
	text = re.sub(r"\s+", " ", text).strip()
	# A leftover structured repr (list/dict/table) is noise — show a safe generic.
	if not text or text[0] in "[{" or text[:2] == "[[":
		return _("This request can't be approved for the selected day(s).")
	return text


# ---------------------------------------------------------------------------
# Employee self-service profile edits (approved employees)
# ---------------------------------------------------------------------------

# Fields an approved employee may edit on their OWN Employee record via the
# self-service Profile page. Deliberately narrow and self-service-safe:
# contact + emergency details, a short personal set, and the Education /
# External Work History child tables. NEVER bank, salary, CNIC, DOB, status,
# department or anything HR owns. Several of these sit at Employee permlevel 1
# (ESS has read-only), so the save authorizes the caller as the record's own
# owner and then writes with ignore_permissions -- the same controlled-bypass
# pattern as hrms.onboarding.save_onboarding_fields, minus the onboarding-
# status gate (this is for employees PAST onboarding).
SELF_EDITABLE_PROFILE_FIELDS = {
	"cell_number",
	"personal_email",
	"current_address",
	"permanent_address",
	"person_to_be_contacted",
	"emergency_phone_number",
	"relation",
	"marital_status",
	"bio",
	"education",
	"external_work_history",
}


@frappe.whitelist()
def save_profile_fields(values: dict | str) -> dict:
	"""Owner-only self-service save of a restricted field set on the CALLER'S
	OWN Employee record, regardless of onboarding status.

	The employee is resolved from the session (never an arbitrary name), so a
	caller can only ever write their own record. The writable set is enforced
	here; the save runs ignore_permissions to clear the permlevel-1 field
	restrictions ESS logins hit (see setup/permissions/apply_self_service.py).
	Must never be widened into a generic set-any-field endpoint.
	"""
	import json

	if isinstance(values, str):
		values = json.loads(values)
	if not isinstance(values, dict) or not values:
		frappe.throw(_("Nothing to save."))

	employee = frappe.db.get_value("Employee", {"user_id": frappe.session.user}, "name")
	if not employee:
		frappe.throw(_("No employee record is linked to your account."), frappe.PermissionError)

	invalid = set(values.keys()) - SELF_EDITABLE_PROFILE_FIELDS
	if invalid:
		frappe.throw(_("These fields can't be edited here: {0}").format(", ".join(sorted(invalid))))

	emp = frappe.get_doc("Employee", employee)
	for fieldname, value in values.items():
		emp.set(fieldname, value)
	emp.save(ignore_permissions=True)
	frappe.db.commit()
	return {"ok": True, "employee": employee}
