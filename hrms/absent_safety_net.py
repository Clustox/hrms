"""Safety net: a recent working day with a genuine check-in must never stay Absent.

Attendance can be left Absent even though the employee punched in/out, when their
check-ins never linked to the shift that was processed -- e.g. a noon-starter on an
evening shift whose early check-in falls before the shift's check-in window, so it
lands shift=NULL and the shift's auto-attendance can't see it (CT-00107 Maryam Rashid,
9 Dec). The shifts are configured "Present if any check-in" (working_hours_threshold_
for_absent = 0), so the intent is already that any check-in means present; this hourly
reconcile enforces that intent regardless of why a punch didn't link.

It only flips Absent -> Present (never touches Present/On Leave/WFH/Half Day), only for
recent days (excludes today, still open), and computes in/out/hours from the day's own
check-ins. Clustox has no overnight shifts, so a punch before 06:00 is a prior-day
spillover (an overnight check-out), not a presence signal on its own.
"""

from datetime import timedelta

SESSION_MAX_HOURS = 18
WINDOW_DAYS = 5
_SPILLOVER_BEFORE_HOUR = 6  # a lone punch before this hour is a prior-day overnight check-out


def work_session(times):
    """Given a day's check-in datetimes (any order), return (in_dt, out_dt_or_None,
    hours) if the day shows presence, else None.

    - A punch from 06:00 onward is the presence signal (no overnight shifts at Clustox).
      If the only punches are before 06:00, they are the previous day's overnight
      check-out spilling over -> not presence -> None.
    - in = first punch at/after 06:00; out = last punch of the day (None if only one);
      hours = span capped at SESSION_MAX_HOURS.
    """
    if not times:
        return None
    ts = sorted(times)
    day_punches = [t for t in ts if t.hour >= _SPILLOVER_BEFORE_HOUR]
    if not day_punches:
        return None
    first = day_punches[0]
    last = ts[-1]
    if last <= first:
        return first, None, 0.0
    span_h = (last - first).total_seconds() / 3600.0
    hours = round(min(span_h, SESSION_MAX_HOURS), 2)
    return first, last, hours


def reconcile_absent_with_checkins(window_days: int = WINDOW_DAYS) -> int:
    """Hourly: flip recent Absent days that actually have check-ins to Present.
    Returns the number of days corrected. Idempotent, email-muted, per-record isolation."""
    import frappe

    frappe.flags.mute_emails = 1
    today = frappe.utils.getdate()
    start = frappe.utils.add_days(today, -window_days)
    rows = frappe.get_all(
        "Attendance",
        filters=[
            ["status", "=", "Absent"],
            ["docstatus", "=", 1],
            ["attendance_date", ">=", start],
            ["attendance_date", "<", today],
        ],
        fields=["name", "employee", "attendance_date"],
    )
    fixed = 0
    for r in rows:
        try:
            if _reconcile_one(r["name"], r["employee"], r["attendance_date"]):
                fixed += 1
                frappe.db.commit()
        except Exception:
            frappe.db.rollback()
            frappe.log_error(title="reconcile_absent_with_checkins", message=frappe.get_traceback())
    return fixed


def _reconcile_one(att_name, employee, date) -> bool:
    import frappe

    day_checkins = frappe.get_all(
        "Employee Checkin",
        filters=[
            ["employee", "=", employee],
            ["time", ">=", f"{date} 00:00:00"],
            ["time", "<", f"{frappe.utils.add_days(date, 1)} 00:00:00"],
        ],
        pluck="time",
    )
    sess = work_session([frappe.utils.get_datetime(t) for t in day_checkins])
    if not sess:
        return False  # no genuine check-in -> leave Absent
    in_dt, out_dt, hours = sess
    frappe.db.set_value(
        "Attendance",
        att_name,
        {"status": "Present", "in_time": in_dt, "out_time": out_dt, "working_hours": hours},
        update_modified=False,
    )
    return True
