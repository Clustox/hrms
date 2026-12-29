"""Clustox Leave Policy (v1.3) enforcement — server-side validations on Leave
Application / Leave Allocation, applied everywhere (/hrms PWA, desk, API).

Registered via hooks.py `doc_events`. Rules that the policy states but Frappe
does not enforce natively are implemented here:

  * gender restriction (Maternity = Female, Paternity = Male)
  * probation (first 90 days): Casual blocked, Sick capped at 2
  * no leave during the notice/resignation period
  * Casual cannot be combined with another leave or an adjacent holiday
  * sandwich leave (leave immediately before AND after a holiday) not allowed
    -- Casual Leave only
  * medical proof (attachment) required for Sick Leave over 2 days
  * Compensatory Off expires 1 month after it is earned

Enforcement = HARD BLOCK. Users holding an HR/override role bypass the rules
only when applying on ANOTHER employee's behalf (approved exceptions /
emergencies); their OWN leave always follows the policy. No leave type has an
advance-notice requirement: leave can be applied for any time before its start
date and up to 7 days after it (see validate_backdate_limit).
"""

import frappe
from frappe import _
from frappe.utils import add_days, date_diff, formatdate, getdate, today

OVERRIDE_ROLES = {"HR Manager", "HR User", "System Manager", "Administrator"}
PROBATION_DAYS = 90
# Employees may record leave starting at most this many calendar days in the past.
BACKDATE_LIMIT_DAYS = 7

ANNUAL = "Annual Leave"
SICK = "Sick Leave"
CASUAL = "Casual Leave"
COMP_OFF = "Compensatory Off"

GENDER_REQUIRED = {"Maternity Leave": "Female", "Paternity Leave": "Male"}


def _bypass(doc) -> bool:
    """Override roles bypass the rules only when acting on ANOTHER employee's
    behalf (e.g. HR recording an approved exception). A user's own leave always
    follows the policy, even for HR / Admin."""
    if not (set(frappe.get_roles()) & OVERRIDE_ROLES):
        return False
    owner_user = frappe.db.get_value("Employee", doc.employee, "user_id")
    return owner_user != frappe.session.user


def _holiday_list(employee: str):
    try:
        from hrms.hr.utils import get_holiday_list_for_employee
        return get_holiday_list_for_employee(employee, raise_exception=False)
    except Exception:
        return None


def _is_holiday(hl, d) -> bool:
    return bool(hl) and bool(
        frappe.db.exists("Holiday", {"parent": hl, "holiday_date": getdate(d)})
    )


def _is_public_holiday(hl, d) -> bool:
    """A NAMED public holiday only (weekly_off=0), excluding ordinary weekends.
    Used for the Casual-leave adjacency rule: the Clustox holiday list stores
    every weekend as a weekly_off Holiday row, so treating those as "holidays"
    would block almost every Monday/Friday Casual leave. Weekends still count
    for the sandwich rule (via _is_holiday) -- bridging a weekend is the point
    of a sandwich -- but not for plain Casual adjacency."""
    return bool(hl) and bool(
        frappe.db.exists(
            "Holiday", {"parent": hl, "holiday_date": getdate(d), "weekly_off": 0}
        )
    )


def _other_leave_on(doc, d) -> bool:
    """True if the employee has another (non-cancelled) leave covering day d."""
    return bool(frappe.db.exists("Leave Application", {
        "employee": doc.employee,
        "docstatus": ["<", 2],
        "name": ["!=", doc.name or "new"],
        "from_date": ["<=", getdate(d)],
        "to_date": [">=", getdate(d)],
    }))


def _sick_days_in_probation(doc, doj, prob_end) -> float:
    rows = frappe.get_all(
        "Leave Application",
        filters={
            "employee": doc.employee, "leave_type": SICK, "docstatus": ["<", 2],
            "name": ["!=", doc.name or "new"],
            "from_date": [">=", doj], "to_date": ["<", prob_end],
        },
        fields=["total_leave_days"],
    )
    return sum((r.total_leave_days or 0) for r in rows)


def _sandwiched_on(doc, hl, boundary_day) -> bool:
    """Skip a run of holidays outward from boundary_day; if the first working day
    reached is another leave day, this application sandwiches that holiday run."""
    if not _is_holiday(hl, boundary_day):
        return False  # no holiday immediately adjacent -> no sandwich on this side
    step = -1 if getdate(boundary_day) <= getdate(doc.from_date) else 1
    cur = boundary_day
    for _i in range(10):  # skip the run of holidays outward
        if not _is_holiday(hl, cur):
            break
        cur = add_days(cur, step)
    return _other_leave_on(doc, cur)


def validate_leave_application(doc, method=None):
    if _bypass(doc):
        return

    lt = doc.leave_type
    frm = getdate(doc.from_date)
    to = getdate(doc.to_date)
    days = doc.total_leave_days or (date_diff(to, frm) + 1)
    emp = frappe.get_doc("Employee", doc.employee)

    # 0) half-day only for Casual Leave (policy: half-day = 0.5 of a Casual day)
    if doc.half_day and lt != CASUAL:
        frappe.throw(_("Half-day leave is only available for Casual Leave."))

    # 1) gender
    req_gender = GENDER_REQUIRED.get(lt)
    if req_gender and (emp.get("gender") or "") != req_gender:
        frappe.throw(_("{0} is only available to {1} employees.").format(lt, req_gender))

    # 3) (no advance-notice rule: no leave type needs a minimum notice period. An
    #    employee may apply any time before the start date, and up to
    #    BACKDATE_LIMIT_DAYS after it -- see validate_backdate_limit.)

    # 4) probation (first 90 days from joining, unless confirmed earlier)
    doj = getdate(emp.date_of_joining) if emp.get("date_of_joining") else None
    if doj:
        conf = getdate(emp.get("final_confirmation_date")) if emp.get("final_confirmation_date") else None
        prob_end = conf or add_days(doj, PROBATION_DAYS)
        if frm < prob_end:
            if lt == CASUAL:
                frappe.throw(_("Casual Leave is not permitted during probation "
                               "(until {0}).").format(prob_end))
            if lt == SICK and _sick_days_in_probation(doc, doj, prob_end) + days > 2:
                frappe.throw(_("During probation, Sick Leave is capped at 2 days."))

    # 5) no leave during notice / resignation period
    rel = getdate(emp.get("relieving_date")) if emp.get("relieving_date") else None
    if rel and getdate(today()) <= frm <= rel:
        frappe.throw(_("Leave cannot be availed during the notice / resignation period."))

    # 6) casual cannot combine with another leave or an adjacent PUBLIC holiday.
    #    Ordinary weekends are intentionally NOT counted here (that would block
    #    every Monday/Friday casual); the sandwich rule below still guards the
    #    bridge-a-weekend case.
    hl = _holiday_list(doc.employee)
    if lt == CASUAL:
        if _is_public_holiday(hl, add_days(frm, -1)) or _is_public_holiday(hl, add_days(to, 1)):
            frappe.throw(_("Casual Leave cannot be combined with a public holiday."))
        if _other_leave_on(doc, add_days(frm, -1)) or _other_leave_on(doc, add_days(to, 1)):
            frappe.throw(_("Casual Leave cannot be combined with another leave."))

    # 7) sandwich leave (leave immediately before AND after a holiday run) --
    #    applies to Casual Leave only; other leave types may bridge holidays.
    if lt == CASUAL and hl and (_sandwiched_on(doc, hl, add_days(frm, -1))
                                or _sandwiched_on(doc, hl, add_days(to, 1))):
        frappe.throw(_("Sandwich leave is not allowed — you cannot take leave "
                       "immediately before and after a holiday/weekend."))


def validate_leave_application_on_submit(doc, method=None):
    """Medical proof required for Sick Leave over 2 days (checked at submit,
    once attachments can exist)."""
    if _bypass(doc):
        return
    days = doc.total_leave_days or 0
    if doc.leave_type == SICK and days > 2:
        has_file = frappe.db.exists("File", {
            "attached_to_doctype": "Leave Application",
            "attached_to_name": doc.name,
        })
        if not has_file:
            frappe.throw(_("Sick Leave over 2 days requires a medical document "
                           "to be attached."))


def validate_backdate_limit(doc, method=None):
    """Employees may apply for leave starting up to BACKDATE_LIMIT_DAYS (7)
    calendar days in the past -- so a missed/emergency leave can be recorded
    after the fact -- but no further back. Start dates older than the window are
    hard-blocked.

    Only the applicant applying for their OWN leave is limited. An approver /
    manager (or HR) acting on someone else's request is never blocked, so a
    manager can approve a team member's leave at any time after it was raised,
    even once it has aged past the window. HR / System Manager / Administrator
    are additionally exempt for their own corrections. This is a fixed-window
    replacement
    for Frappe's all-or-nothing `restrict_backdated_leave_application` setting,
    which is therefore turned OFF for this site -- if that setting is ever turned
    back on it would block employees before this rule runs.

    The window is the same for every leave type."""
    if not doc.get("from_date"):
        return
    # Apply-time rule: it limits the EMPLOYEE applying for their OWN leave. An
    # approver / manager / HR acting on someone else's request is never blocked --
    # approval happens later than the request, so "today" has moved on, and a
    # manager must be able to approve their team's requests at any time after they
    # were raised (HR request, Faryal 2026-11-18). Without this, a request that was
    # within the window when raised became un-approvable once it aged past 7 days.
    owner_user = frappe.db.get_value("Employee", doc.employee, "user_id")
    if owner_user != frappe.session.user:
        return
    if set(frappe.get_roles()) & OVERRIDE_ROLES:
        return  # HR / Admin may backdate their own corrections too, unchanged
    days_back = date_diff(getdate(today()), getdate(doc.from_date))
    if days_back > BACKDATE_LIMIT_DAYS:
        earliest = add_days(getdate(today()), -BACKDATE_LIMIT_DAYS)
        frappe.throw(
            _("Leave can be backdated by at most {0} days. The earliest start "
              "date you can apply for is {1}.").format(BACKDATE_LIMIT_DAYS, formatdate(earliest))
        )


def cap_compensatory_off_expiry(doc, method=None):
    """Compensatory Off must be availed within 1 month of being earned."""
    if doc.leave_type != COMP_OFF or not doc.get("from_date"):
        return
    limit = add_days(getdate(doc.from_date), 30)
    if doc.get("to_date") and getdate(doc.to_date) > limit:
        doc.to_date = limit


def submit_approved_leave(leave):
    """Submit a single Approved-but-draft Leave Application."""
    doc = frappe.get_doc("Leave Application", leave)
    if doc.docstatus == 0 and doc.status == "Approved":
        doc.flags.ignore_permissions = True
        doc.submit()


def _stuck_leave_already_flagged(name):
    """True once an open ToDo exists for this leave. The ToDo is both the HR
    signal and the de-dup key: while it is open we neither re-log nor re-notify."""
    return bool(
        frappe.db.exists(
            "ToDo",
            {"reference_type": "Leave Application", "reference_name": name, "status": "Open"},
        )
    )


def flag_stuck_leave(name):
    """Surface a leave that stays Approved-but-draft because submit keeps failing
    (most often: approved beyond the employee's balance).

    Without this, submit_approved_drafts retries -- and error-logs -- such a leave
    on EVERY scheduler tick, forever (one real case logged 5k+ errors). Here we
    log the failure once and open a single High-priority ToDo for the approver;
    while that ToDo is open we stay silent, so a permanently-stuck leave can't
    spam the Error Log. The approver resolves it (fix balance and it submits on
    the next tick, or reject it) and closes the ToDo."""
    if _stuck_leave_already_flagged(name):
        return
    frappe.log_error(title=f"auto-submit approved leave {name} failed", message=frappe.get_traceback())
    approver = frappe.db.get_value("Leave Application", name, "leave_approver")
    todo = frappe.get_doc(
        {
            "doctype": "ToDo",
            "reference_type": "Leave Application",
            "reference_name": name,
            "allocated_to": approver,
            "priority": "High",
            "description": (
                f"Leave {name} is approved but could not be finalised automatically "
                "(it fails validation on submit -- most often insufficient leave "
                "balance). Open it and either resolve the issue and submit it, or "
                "reject it."
            ),
        }
    )
    todo.flags.ignore_permissions = True
    todo.insert(ignore_permissions=True)
    frappe.db.commit()


def submit_approved_drafts():
    """Scheduler ("all" event): finalise any leave left as Approved-but-draft.

    Approval IS the finalisation -- a leave saved as "Approved" without being
    submitted looks approved but doesn't deduct the balance or create the
    "On Leave" attendance, so the employee wrongly shows Absent on those days.
    This submits such leaves automatically (a few minutes after approval; the
    "all" event runs on every scheduler tick). Only approvers can reach the
    Approved status (the applicant's status options are restricted), so
    finalising here is safe. Each leave is committed/rolled back on its own so
    one bad leave (e.g. insufficient balance) can't block the rest -- and a leave
    that can NEVER submit is flagged once (flag_stuck_leave) instead of being
    retried-and-logged on every tick."""
    for name in frappe.get_all("Leave Application", {"status": "Approved", "docstatus": 0}, pluck="name"):
        try:
            submit_approved_leave(name)
            frappe.db.commit()
        except Exception:
            frappe.db.rollback()
            flag_stuck_leave(name)


HR_ROLES = {"HR Manager", "HR User", "System Manager"}


def delete_cancelled_attendance(doc, method=None):
    """on_trash of a *cancelled* Leave Application: remove its cancelled
    "On Leave" Attendance records first.

    Cancelling a leave cancels (docstatus 2) the Attendance it created, but
    those rows still link back to the leave, and Frappe's link check then
    refuses to delete the leave ("linked with Attendance ..."). They are
    already cancelled -- no balance or attendance effect left -- so clearing
    them is what lets HR delete a cancelled leave. Runs before the link check
    (on_trash fires first); a leave that is still submitted is never deleted
    (Frappe requires cancelling it first), so only docstatus 2 is handled."""
    if doc.docstatus != 2:
        return
    for name in frappe.get_all(
        "Attendance", {"leave_application": doc.name, "docstatus": 2}, pluck="name"
    ):
        frappe.delete_doc("Attendance", name, ignore_permissions=True, force=True)


@frappe.whitelist()
def delete_leave_application(name: str) -> str:
    """HR-only: delete a Leave Application in one step, including an Approved
    (submitted) one -- cancel it first (reversing its balance deduction and its
    "On Leave" attendance), then delete it. Frappe itself only allows deleting
    cancelled/draft documents, so this is the portal's single "Delete" action."""
    if not HR_ROLES & set(frappe.get_roles()):
        frappe.throw(_("Only HR can delete an approved leave."), frappe.PermissionError)

    doc = frappe.get_doc("Leave Application", name)
    if doc.docstatus == 1:
        doc.cancel()
    frappe.delete_doc("Leave Application", name)
    return name

