"""One-off: pre-assign event-based leaves to all confirmed active employees for 2027
so HR doesn't have to allocate them case-by-case (Hamad/Faryal, 2027-01-01).

Data source = HR's reviewed sheet (clustox_active_employee_leaves_2027.xlsx):
gender (corrected from the "Prefer not to say" import default) + who has already
availed Hajj / Marriage. Passed in as /tmp/sheet_data.json = [{code,gender,hajj,marr}].

Decisions (confirmed with Hamad):
  * Gender from the sheet is written back to the Employee record (fixes 60 records).
  * Confirmed employees only — probationers (<3 months at 2027-01-01) are excluded
    (policy: probation gets Sick only); they get these on confirmation.
  * One-time backfill — NOT wired into renewal/onboarding. Window = 2027 only
    (2027-01-01 .. 2027-12-31); HR re-allocates annually.
  * Paternity -> Male, Maternity (paid 42) -> Female, Hajj 10 -> all minus already-taken,
    Marriage 3 -> all minus already-taken, Religious 5 -> gap-fill (overlap guard skips
    the ~97 who already hold the 3-yr allocation).
  * Bereavement / Compensatory / Long Service are DISCONTINUED — not allocated.
  * Maternity Leave (Unpaid) is is_lwp=1, and Frappe refuses to allocate a balance for
    a leave-without-pay type ("cannot be allocated since it is leave without pay").
    That is correct: unpaid leave needs no balance — the employee applies for it (LWP)
    when she goes on maternity. So the unpaid 6 weeks is intentionally NOT pre-allocated.

Notifications muted (send_leave_notification=0 + mute_emails=1), per-employee savepoints,
overlap guard makes it idempotent/re-runnable.

  bench --site hrms.localhost execute hrms.assign_event_leaves_2027.run
"""
import json
import frappe
from frappe.utils import getdate

try:
    from hrms.renewal_2027_logic import classify
except ImportError:
    from renewal_2027_logic import classify

YS = getdate("2027-01-01")
WIN_FROM, WIN_TO = "2027-01-01", "2027-12-31"
SHEET_PATH = "/tmp/sheet_data.json"

# (leave_type, qty, rule)  rule in {male, female, not_hajj, not_marriage, all}
PLAN = [
    ("Paternity Leave", 3, "male"),
    ("Maternity Leave", 42, "female"),            # 6 weeks PAID
    # "Maternity Leave (Unpaid)" is is_lwp -> cannot be allocated; applied-for when needed.
    ("Hajj Umrah Leave", 10, "not_hajj"),
    ("Marriage Leave", 3, "not_marriage"),
    ("Religious Leave", 5, "all"),                # gap-fill; overlap guard skips existing
]


def _overlaps(emp, lt):
    return frappe.db.sql(
        """SELECT name FROM `tabLeave Allocation` WHERE employee=%s AND leave_type=%s
           AND docstatus!=2 AND from_date<=%s AND to_date>=%s LIMIT 1""",
        (emp, lt, WIN_TO, WIN_FROM))


def _create(emp, lt, qty):
    la = frappe.new_doc("Leave Allocation")
    la.employee = emp
    la.leave_type = lt
    la.from_date, la.to_date = WIN_FROM, WIN_TO
    la.new_leaves_allocated = qty
    la.insert(ignore_permissions=True)
    la.submit()
    return la


def run(dry_run=False):
    sheet = {d["code"]: d for d in json.load(open(SHEET_PATH))}
    prev = frappe.db.get_single_value("HR Settings", "send_leave_notification")
    if not dry_run:
        frappe.db.set_single_value("HR Settings", "send_leave_notification", 0)
        frappe.db.commit()
        frappe.clear_cache()
        frappe.flags.mute_emails = 1

    emps = frappe.get_all("Employee", filters={"status": "Active"},
                          fields=["name", "employee_name", "gender", "date_of_joining"], order_by="name")
    gender_updated = 0
    created = {lt: 0 for lt, _, _ in PLAN}
    skipped = {lt: 0 for lt, _, _ in PLAN}
    failed = []
    for e in emps:
        s = sheet.get(e.name)
        if not s:
            continue
        if s["gender"] and s["gender"] != (e.gender or ""):
            if not dry_run:
                frappe.db.set_value("Employee", e.name, "gender", s["gender"], update_modified=False)
            gender_updated += 1
        eff = s["gender"] or e.gender
        doj = getdate(e.date_of_joining) if e.date_of_joining else None
        if doj is None or classify(doj, YS) == "probation":
            continue
        for lt, qty, rule in PLAN:
            ok = (rule == "all"
                  or (rule == "male" and eff == "Male")
                  or (rule == "female" and eff == "Female")
                  or (rule == "not_hajj" and not s["hajj"])
                  or (rule == "not_marriage" and not s["marr"]))
            if not ok:
                continue
            if _overlaps(e.name, lt):
                skipped[lt] += 1
                continue
            if dry_run:
                created[lt] += 1
                continue
            sp = "evt"
            frappe.db.savepoint(sp)
            try:
                _create(e.name, lt, qty)
                created[lt] += 1
            except Exception as ex:
                frappe.db.rollback(save_point=sp)
                failed.append((e.name, lt, str(ex)[:90]))

    if not dry_run:
        frappe.db.commit()
        frappe.db.set_single_value("HR Settings", "send_leave_notification", prev or 0)
        frappe.db.commit()
        frappe.clear_cache()

    print("gender_updated:", gender_updated)
    print("created:", dict(created), "total:", sum(created.values()))
    print("skipped(overlap):", dict(skipped))
    print("failed:", len(failed))
    for f in failed[:30]:
        print("  ", f)
    return {"gender_updated": gender_updated, "created": created, "failed": len(failed)}
