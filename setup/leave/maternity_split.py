"""Maternity leave: 12 weeks total = 6 wks PAID + 6 wks UNPAID, calendar days.

HR (Faryal, 2026-12-31): maternity should count CALENDAR days (weekends
included) and an employee may additionally take 6 weeks UNPAID leave, for a
12-week total quota.

This splits the single "Maternity Leave" type into two event-based types:
  * "Maternity Leave"          -- 6 wks PAID,   42 calendar days (include_holiday=1)
  * "Maternity Leave (Unpaid)" -- 6 wks UNPAID, 42 calendar days (is_lwp=1, include_holiday=1)

Both are female-only (enforced in hrms.leave_rules.GENDER_REQUIRED) and
event-based (HR allocates per case when an employee goes on maternity).

Idempotent -- safe to re-run. EXISTING Maternity Leave allocations and
applications are deliberately left untouched: max_leaves_allowed gates only the
creation of a NEW allocation, and include_holiday affects only how a NEW
application counts its days, so no historical record changes. The unpaid type
inherits the paid type's current `applicable_after` (service gate) so the two
stay consistent without changing the existing gate.

Run on prod via the bench console:
    exec(open('/tmp/maternity_split.py').read(), ns := {}); ns['run']()
"""
import frappe

PAID = "Maternity Leave"
UNPAID = "Maternity Leave (Unpaid)"
CAL_WEEKS_DAYS = 42  # 6 calendar weeks


def _configure(name, *, is_lwp, applicable_after):
    """Create or update a maternity leave type. `applicable_after=None` leaves an
    existing type's service gate as-is."""
    if frappe.db.exists("Leave Type", name):
        d = frappe.get_doc("Leave Type", name)
    else:
        d = frappe.get_doc({"doctype": "Leave Type", "leave_type_name": name})
    d.max_leaves_allowed = CAL_WEEKS_DAYS
    d.include_holiday = 1
    d.is_lwp = 1 if is_lwp else 0
    d.is_carry_forward = 0
    if applicable_after is not None:
        d.applicable_after = applicable_after
    d.flags.ignore_permissions = True
    d.save(ignore_permissions=True)
    return d


def run():
    # Leave-type edits do not send mail, but mute defensively per the standing rule.
    frappe.flags.mute_emails = 1
    # paid: reconfigure in place, keep its existing service gate
    paid = _configure(PAID, is_lwp=False, applicable_after=None)
    # unpaid: new type, inherit the paid type's service gate so they match
    unpaid = _configure(UNPAID, is_lwp=True, applicable_after=paid.applicable_after)
    frappe.db.commit()
    for d in (paid, unpaid):
        print(f"{d.name}: max={d.max_leaves_allowed} incl_holiday={d.include_holiday} "
              f"is_lwp={d.is_lwp} cf={d.is_carry_forward} applicable_after={d.applicable_after}")
