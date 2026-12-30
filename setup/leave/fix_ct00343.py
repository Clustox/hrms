"""One-off prod fix for CT-00343 (Muhammad Talha). A stray Annual allocation
HR-LAL-2026-00840 was dated 2026-10-29 -> 2027-12-31, bleeding into 2027 and
blocking his proper Jan-1 2027 Annual allocation. Shrink it (and its 2027-dated
ledger rows) to end 2026-12-31. His balance nets to 0 and must stay 0 (guarded).

Does NOT restore his cancelled original 2026 Annual (HR-LAL-2026-00061) — that
is an HR policy question, flagged separately.

  bench --site hrms.localhost execute hrms.fix_ct00343.run
"""
import frappe

ALLOC, EMP, LT = "HR-LAL-2026-00840", "CT-00343", "Annual Leave"
OLD_TO, NEW_TO = "2027-12-31", "2026-12-31"


def _bal():
    return frappe.db.sql(
        "SELECT COALESCE(SUM(leaves),0) FROM `tabLeave Ledger Entry` "
        "WHERE employee=%s AND leave_type=%s AND docstatus=1", (EMP, LT))[0][0]


def run():
    frappe.flags.mute_emails = 1
    a = frappe.db.get_value("Leave Allocation", ALLOC,
                            ["employee", "leave_type", "from_date", "to_date"], as_dict=True)
    print("alloc_before:", dict(a))
    assert a.employee == EMP, f"employee mismatch {a.employee}"
    assert a.leave_type == LT, f"type mismatch {a.leave_type}"
    if str(a.to_date) == NEW_TO:
        print("already fixed — skipping")
        return
    assert str(a.to_date) == OLD_TO, f"unexpected to_date {a.to_date}"

    bal_before = _bal()
    print("annual_balance_before:", bal_before)

    frappe.db.set_value("Leave Allocation", ALLOC, "to_date", NEW_TO, update_modified=False)
    frappe.db.sql(
        "UPDATE `tabLeave Ledger Entry` SET to_date=%s "
        "WHERE employee=%s AND leave_type=%s AND to_date=%s", (NEW_TO, EMP, LT, OLD_TO))
    frappe.db.commit()

    bal_after = _bal()
    print("annual_balance_after:", bal_after)
    print("alloc_after_to_date:", frappe.db.get_value("Leave Allocation", ALLOC, "to_date"))
    ov = frappe.db.sql(
        "SELECT name,to_date FROM `tabLeave Allocation` WHERE employee=%s AND leave_type=%s "
        "AND docstatus!=2 AND from_date<='2027-12-31' AND to_date>='2027-01-01'", (EMP, LT))
    print("remaining_2027_annual_overlap:", ov)
    assert bal_before == bal_after, "BALANCE CHANGED — investigate!"
    print("OK: balance unchanged, no 2027 overlap" if not ov else "WARN: still overlapping")
