"""Team-lead monthly CSV reports: hours logged + leaves taken.

A team lead downloads two reports for a chosen month, covering their DIRECT
reports only (employees whose `reports_to` is the lead) -- the same scope as the
rest of the team-visibility model (see request_visibility.py):

  * hours  -> one row per report: total worked hours + present/leave/absent days
  * leaves -> one row per report: days taken that month per leave type + total

Each endpoint returns ``{"columns": [...], "rows": [[...]]}`` so the frontend can
write a CSV generically. Scoped to the caller's own team, so there's nothing to
leak -- a lead only ever gets their own direct reports.
"""

import frappe
from frappe import _
from frappe.utils import flt, getdate


def _caller_employee():
	return frappe.db.get_value("Employee", {"user_id": frappe.session.user}, "name")


def _direct_reports(emp):
	return frappe.get_all(
		"Employee",
		filters={"reports_to": emp, "status": "Active"},
		fields=["name", "employee_name"],
		order_by="employee_name",
	)


@frappe.whitelist()
def team_report(from_date: str, to_date: str, kind: str):
	"""Report over an arbitrary date range [from_date, to_date] (inclusive),
	`kind` = 'hours' | 'leaves'. Scoped to the caller's direct reports."""
	frm, to = getdate(from_date), getdate(to_date)
	if to < frm:
		frappe.throw(_("The end date can't be before the start date."))
	emp = _caller_employee()
	if not emp:
		frappe.throw(_("No employee record is linked to your account."))
	reports = _direct_reports(emp)
	if not reports:
		return {"columns": [], "rows": [], "empty": True}
	frm, to = str(frm), str(to)
	if kind == "hours":
		return _hours_report(reports, frm, to)
	if kind == "leaves":
		return _leaves_report(reports, frm, to)
	frappe.throw(_("Unknown report kind: {0}").format(kind))


def _attendance_counts(names, frm, to):
	rows = frappe.db.sql(
		"""SELECT employee, status, COUNT(*) c FROM `tabAttendance`
		   WHERE employee IN %(e)s AND attendance_date BETWEEN %(f)s AND %(t)s AND docstatus < 2
		   GROUP BY employee, status""",
		{"e": names, "f": frm, "t": to}, as_dict=True,
	)
	out = {}
	for r in rows:
		out.setdefault(r.employee, {})[r.status] = r.c
	return out


def _hours_report(reports, frm, to):
	from hrms.api import _get_employee_attendance_timesheet

	names = [r.name for r in reports]
	counts = _attendance_counts(names, frm, to)
	columns = ["Employee", "Name", "Total Hours", "Present Days", "Leave Days", "Absent Days"]
	rows = []
	for r in reports:
		ts = _get_employee_attendance_timesheet(r.name, frm, to)
		total = round(sum(flt(x.get("working_hours")) for x in ts), 2)
		cc = counts.get(r.name, {})
		leave_days = cc.get("On Leave", 0) + 0.5 * cc.get("Half Day", 0)
		rows.append([
			r.name, r.employee_name, total,
			cc.get("Present", 0), leave_days, cc.get("Absent", 0),
		])
	return {"columns": columns, "rows": rows}


def _leaves_report(reports, frm, to):
	names = [r.name for r in reports]
	# days on leave that month, per employee + leave type (On Leave = 1, Half Day = 0.5)
	data = frappe.db.sql(
		"""SELECT employee, leave_type,
		       SUM(CASE WHEN status = 'On Leave' THEN 1 WHEN status = 'Half Day' THEN 0.5 ELSE 0 END) days
		   FROM `tabAttendance`
		   WHERE employee IN %(e)s AND attendance_date BETWEEN %(f)s AND %(t)s AND docstatus < 2
		     AND leave_type IS NOT NULL AND leave_type != ''
		   GROUP BY employee, leave_type""",
		{"e": names, "f": frm, "t": to}, as_dict=True,
	)
	types = sorted({d.leave_type for d in data})
	per = {}
	for d in data:
		per.setdefault(d.employee, {})[d.leave_type] = flt(d.days)
	columns = ["Employee", "Name"] + types + ["Total"]
	rows = []
	for r in reports:
		vals = [per.get(r.name, {}).get(t, 0) for t in types]
		rows.append([r.name, r.employee_name] + vals + [round(sum(vals), 2)])
	return {"columns": columns, "rows": rows}


# ---------------------------------------------------------------------------
# Team Reports dashboard (People makeover): a single date-range-driven overview
# for a manager's direct reports, powering the /hrms_next Reports page. Returns
# five datasets in one call. Scoped to the caller's own direct reports, so there
# is nothing to leak. The per-report CSV downloads stay in team_report() above.
# ---------------------------------------------------------------------------

from frappe.utils import add_days, formatdate, getdate as _getdate, nowdate


def _leave_usage(reports, frm, to):
	"""Per direct report: leave days TAKEN by type within [frm, to] (On Leave = 1,
	Half Day = 0.5), the total taken, and a rough remaining annual balance
	(sum of active allocations this year minus approved leave this year)."""
	names = [r.name for r in reports]
	if not names:
		return {"types": [], "rows": []}
	taken = frappe.db.sql(
		"""SELECT employee, leave_type,
		       SUM(CASE WHEN status='On Leave' THEN 1 WHEN status='Half Day' THEN 0.5 ELSE 0 END) days
		   FROM `tabAttendance`
		   WHERE employee IN %(e)s AND attendance_date BETWEEN %(f)s AND %(t)s AND docstatus < 2
		     AND leave_type IS NOT NULL AND leave_type != ''
		   GROUP BY employee, leave_type""",
		{"e": names, "f": frm, "t": to}, as_dict=True,
	)
	types = sorted({d.leave_type for d in taken})
	by_emp = {}
	for d in taken:
		by_emp.setdefault(d.employee, {})[d.leave_type] = flt(d.days)

	# Rough remaining balance for the current year: allocated (active) minus taken.
	year = getdate(nowdate()).year
	yr_start, yr_end = f"{year}-01-01", f"{year}-12-31"
	alloc = {r.employee: flt(r.total) for r in frappe.db.sql(
		"""SELECT employee, SUM(total_leaves_allocated) total FROM `tabLeave Allocation`
		   WHERE employee IN %(e)s AND docstatus = 1 AND from_date <= %(ye)s AND to_date >= %(ys)s
		   GROUP BY employee""",
		{"e": names, "ys": yr_start, "ye": yr_end}, as_dict=True,
	)}
	used_yr = {r.employee: flt(r.total) for r in frappe.db.sql(
		"""SELECT employee, SUM(total_leave_days) total FROM `tabLeave Application`
		   WHERE employee IN %(e)s AND status='Approved' AND docstatus=1
		     AND from_date <= %(ye)s AND to_date >= %(ys)s
		   GROUP BY employee""",
		{"e": names, "ys": yr_start, "ye": yr_end}, as_dict=True,
	)}

	rows = []
	for r in reports:
		per = by_emp.get(r.name, {})
		total = round(sum(per.values()), 2)
		remaining = round(max(0.0, alloc.get(r.name, 0) - used_yr.get(r.name, 0)), 1)
		rows.append({
			"employee": r.name, "employee_name": r.employee_name,
			"by_type": {t: per.get(t, 0) for t in types},
			"total": total, "remaining": remaining,
		})
	return {"types": types, "rows": rows}


def _leaves_calendar(names, frm, to):
	"""Approved leaves of the team overlapping [frm, to] — the 'who's off' view."""
	if not names:
		return []
	out = []
	for la in frappe.get_all(
		"Leave Application",
		filters={"employee": ["in", names], "status": "Approved", "docstatus": 1,
		         "from_date": ["<=", to], "to_date": [">=", frm]},
		fields=["employee_name", "leave_type", "from_date", "to_date", "total_leave_days"],
		order_by="from_date asc, employee_name asc",
	):
		out.append({
			"employee_name": la.employee_name, "leave_type": la.leave_type,
			"from_date": str(la.from_date), "to_date": str(la.to_date),
			"days": flt(la.total_leave_days),
			"label": _range_label(la.from_date, la.to_date),
		})
	return out


def _expense_summary(reports, frm, to):
	"""Per direct report: expense claim counts + amounts by approval status,
	for claims posted within [frm, to]."""
	names = [r.name for r in reports]
	if not names:
		return []
	agg = frappe.db.sql(
		"""SELECT employee, approval_status, COUNT(*) c, SUM(total_claimed_amount) amt
		   FROM `tabExpense Claim`
		   WHERE employee IN %(e)s AND posting_date BETWEEN %(f)s AND %(t)s AND docstatus < 2
		   GROUP BY employee, approval_status""",
		{"e": names, "f": frm, "t": to}, as_dict=True,
	)
	by_emp = {}
	for a in agg:
		bucket = (a.approval_status or "Draft")
		d = by_emp.setdefault(a.employee, {})
		d[bucket] = {"count": a.c, "amount": flt(a.amt)}
	rows = []
	for r in reports:
		d = by_emp.get(r.name, {})
		def pick(status):
			return d.get(status, {"count": 0, "amount": 0.0})
		pending = pick("Draft")
		approved = pick("Approved")
		rejected = pick("Rejected")
		total_amt = round(sum(v["amount"] for v in d.values()), 2)
		rows.append({
			"employee": r.name, "employee_name": r.employee_name,
			"pending": pending, "approved": approved, "rejected": rejected,
			"total_amount": total_amt,
		})
	return rows


def _pending_aging(names):
	"""Pending Leave + WFH requests of the team, with how long each has waited
	(days since creation) — surfaces requests stuck in the queue."""
	if not names:
		return []
	today = getdate(nowdate())
	out = []
	for l in frappe.get_all(
		"Leave Application",
		filters={"employee": ["in", names], "status": "Pending", "docstatus": 0},
		fields=["name", "employee_name", "leave_type", "from_date", "to_date", "creation"],
	):
		out.append({
			"id": l.name, "type": "Leave", "employee_name": l.employee_name,
			"title": l.leave_type, "detail": _range_label(l.from_date, l.to_date),
			"waiting_days": (today - getdate(l.creation)).days,
		})
	for w in frappe.get_all(
		"Attendance Request",
		filters={"employee": ["in", names], "reason": "Work From Home", "status": "Pending", "docstatus": 0},
		fields=["name", "employee_name", "from_date", "to_date", "creation"],
	):
		out.append({
			"id": w.name, "type": "Work from home", "employee_name": w.employee_name,
			"title": "Work from home", "detail": _range_label(w.from_date, w.to_date),
			"waiting_days": (today - getdate(w.creation)).days,
		})
	out.sort(key=lambda r: r["waiting_days"], reverse=True)
	return out


def _range_label(frm, to):
	if str(frm) == str(to):
		return formatdate(frm, "d MMM")
	return f"{formatdate(frm, 'd MMM')} – {formatdate(to, 'd MMM')}"


@frappe.whitelist()
def team_overview(from_date: str, to_date: str) -> dict:
	"""One date-range-driven overview for a manager's direct reports, powering the
	Reports page: attendance summary, leave usage + remaining balance, who's off,
	expense summary, and pending-approval aging. Scoped to the caller's own direct
	reports; returns empty datasets for a non-manager."""
	frm, to = getdate(from_date), getdate(to_date)
	if to < frm:
		frappe.throw(_("The end date can't be before the start date."))
	emp = _caller_employee()
	if not emp:
		frappe.throw(_("No employee record is linked to your account."))
	reports = _direct_reports(emp)
	empty = {
		"empty": True, "attendance": [], "leave_usage": {"types": [], "rows": []},
		"leaves_calendar": [], "expense_summary": [], "pending_aging": [],
	}
	if not reports:
		return empty

	names = [r.name for r in reports]
	frm_s, to_s = str(frm), str(to)

	from hrms.api import get_timesheet_overview
	attendance = get_timesheet_overview(frm_s, to_s, scope="subordinates", page_length=500).get("rows", [])

	return {
		"empty": False,
		"attendance": attendance,
		"leave_usage": _leave_usage(reports, frm_s, to_s),
		"leaves_calendar": _leaves_calendar(names, frm_s, to_s),
		"expense_summary": _expense_summary(reports, frm_s, to_s),
		"pending_aging": _pending_aging(names),
	}
