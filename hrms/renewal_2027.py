"""2027 Leave Renewal applier (Frappe).

Phase 1 (config):   bench --site <site> execute hrms.renewal_2027.run
Phase 3 (allocate): bench --site <site> execute hrms.renewal_2027.apply --kwargs "{'dry_run': True}"
                    bench --site <site> execute hrms.renewal_2027.apply --kwargs "{'dry_run': False}"

Pure rules live in `renewal_2027_logic` (unit-tested, no Frappe). This module
only talks to the DB. Idempotent: existing 2027 allocations are skipped; Leave
Type caps are upserted; period/policy created if absent. Notifications are muted
on the live apply (the round-4 incident fired 213 emails).
"""
import frappe
from frappe.utils import flt, getdate

try:  # on the bench the files sit in the hrms package root
    from hrms.renewal_2027_logic import carry_forward_annual, classify, entitlements
except ImportError:  # local/staging dir
    from renewal_2027_logic import carry_forward_annual, classify, entitlements

COMPANY = "Clustox"
YEAR = 2027
PERIOD_NAME = f"Clustox {YEAR}"
POLICY_NAME = f"Clustox Leave Policy {YEAR}"
FROM_DATE = f"{YEAR}-01-01"
TO_DATE = f"{YEAR}-12-31"

# Phase 1 — only the deltas from the 2026 config.
LEAVE_TYPE_UPDATES = {
    "Casual Leave": {"max_leaves_allowed": 7},
    "Marriage Leave": {"max_leaves_allowed": 3},
    # Maternity split into 6 wks PAID + 6 wks UNPAID (see leave_rules / apply_leave_policy);
    # paid portion is 6 calendar weeks. The unpaid "Maternity Leave (Unpaid)" type is
    # created/configured by the maternity-split migration, not here.
    "Maternity Leave": {"max_leaves_allowed": 42, "applicable_after": 365, "include_holiday": 1},  # 6 calendar weeks, paid
    "Annual Leave": {
        "max_leaves_allowed": 15,          # 10 new + up to 5 carried
        "applicable_after": 182,           # 6-month gate
        "is_carry_forward": 1,
        "maximum_carry_forwarded_leaves": 5,
    },
}
POLICY_ALLOCATION = {"Annual Leave": 10, "Sick Leave": 7, "Casual Leave": 7}

# HR carry-forward overrides for the 2026->2027 Annual renewal (Faryal, 31 Dec 2026
# email). Employee code -> exact Annual leaves to carry from 2026, overriding the
# standard min(unused, 5). HR judgement calls (not derivable from a formula), so the
# numbers are used verbatim. Folded into new_leaves_allocated with carry_forward OFF
# so the carried amount is EXACTLY this number regardless of the real 2026 balance.
# Employees NOT listed here follow the standard min(unused, 5) via Frappe carry_forward.
ANNUAL_CF_OVERRIDES = {
    "CT-00003": 5,  # Ata Rabbi
    "CT-00208": 0,  # Abdullah Sohail
    "CT-00096": 4,  # Ahsan Ejaz
    "CT-00103": 3,  # Huzaifa Aslam
    "CT-00107": 2,  # Maryam Rashid
    "CT-00163": 0,  # Muhammad Hussam
    "CT-00120": 0,  # Dur E Samin Irfan
    "CT-00129": 0,  # Uniza Jabbar
    "CT-00197": 0,  # Syed Qaisar Tanvir
    "CT-00088": 0,  # Fauzia Durrani
    "CT-00277": 0,  # Hammad Ali
    "CT-00110": 0,  # Hadiqa Mazhar
    "CT-00147": 0,  # Asma Naz
    "CT-00158": 1,  # Maha Anis
    "CT-00302": 0,  # Iqra Habib
}


# ---------------------------------------------------------------- Phase 1 ----
def ensure_leave_types():
    for name, props in LEAVE_TYPE_UPDATES.items():
        doc = frappe.get_doc("Leave Type", name)
        for k, v in props.items():
            doc.set(k, v)
        doc.save(ignore_permissions=True)
    frappe.db.commit()


def ensure_leave_period():
    """Reuse any active period already covering the 2027 window. Frappe forbids
    overlapping periods per company, so if one exists (e.g. the 2026 period
    extended into Jan 2027) we reuse it rather than fail. The direct-allocation
    flow does not depend on a dedicated 2027 period."""
    existing = frappe.db.get_value(
        "Leave Period",
        {"from_date": ["<=", TO_DATE], "to_date": [">=", FROM_DATE]},
        "name")
    if existing:
        return existing, False
    doc = frappe.new_doc("Leave Period")
    doc.from_date, doc.to_date, doc.company, doc.is_active = FROM_DATE, TO_DATE, COMPANY, 1
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return doc.name, True


def ensure_leave_policy():
    existing = frappe.db.get_value("Leave Policy", {"title": POLICY_NAME}, "name")
    if existing:
        doc = frappe.get_doc("Leave Policy", existing)
        if doc.docstatus == 0:
            doc.submit()
            frappe.db.commit()
        return existing, False
    doc = frappe.new_doc("Leave Policy")
    doc.title = POLICY_NAME
    for lt, alloc in POLICY_ALLOCATION.items():
        doc.append("leave_policy_details", {"leave_type": lt, "annual_allocation": alloc})
    doc.insert(ignore_permissions=True)
    doc.submit()
    frappe.db.commit()
    return doc.name, True


def run():
    print("RENEWAL2027_P1_START")
    ensure_leave_types()
    period, newp = ensure_leave_period()
    policy, newpol = ensure_leave_policy()
    print(f"period={period} ({'new' if newp else 'existing'})  policy={policy} ({'new' if newpol else 'existing'})")
    for lt in ["Annual Leave", "Casual Leave", "Marriage Leave", "Maternity Leave", "Sick Leave"]:
        d = frappe.get_doc("Leave Type", lt)
        print(f"  {lt:16} max={d.max_leaves_allowed} after={d.applicable_after} "
              f"cf={d.is_carry_forward} maxcf={d.get('maximum_carry_forwarded_leaves')}")
    print("RENEWAL2027_P1_END")


# ---------------------------------------------------------------- Phase 3 ----
def _overlapping(emp, lt):
    """Name of any non-cancelled allocation of this type overlapping the 2027 window."""
    rows = frappe.db.sql(
        """SELECT name FROM `tabLeave Allocation`
           WHERE employee=%s AND leave_type=%s AND docstatus!=2
             AND from_date<=%s AND to_date>=%s LIMIT 1""",
        (emp, lt, TO_DATE, FROM_DATE))
    return rows[0][0] if rows else None


def _create_allocation(emp, lt, qty, carry_forward=0, extra_cf=0):
    la = frappe.new_doc("Leave Allocation")
    la.employee = emp
    la.leave_type = lt
    la.from_date = FROM_DATE
    la.to_date = TO_DATE
    # extra_cf is an explicit HR-approved carry-forward folded into the fresh grant
    # (used for ANNUAL_CF_OVERRIDES employees, where carry_forward stays off).
    la.new_leaves_allocated = flt(qty) + flt(extra_cf)
    if carry_forward:
        la.carry_forward = 1   # Frappe pulls unused (<= maximum_carry_forwarded_leaves) from 2026
    la.insert(ignore_permissions=True)
    la.submit()
    return la


def apply(dry_run=True, only=None):
    """Create 2027 allocations. `only` = list of leave types to restrict to
    (e.g. ["Sick Leave","Casual Leave"] now, ["Annual Leave"] on Jan 1).
    None = all. Overlap guard makes every variant idempotent / re-runnable."""
    only = set(only) if only else None
    print("RENEWAL2027_APPLY_START", "DRY" if dry_run else "LIVE",
          "only=" + (",".join(sorted(only)) if only else "ALL"))
    prev_notif = frappe.db.get_single_value("HR Settings", "send_leave_notification")
    if not dry_run:
        frappe.db.set_single_value("HR Settings", "send_leave_notification", 0)
        frappe.db.commit()
        frappe.clear_cache()
        frappe.flags.mute_emails = 1

    ys, ye = getdate(FROM_DATE), getdate(TO_DATE)
    emps = frappe.get_all("Employee", filters={"status": "Active"},
                          fields=["name", "employee_name", "date_of_joining"], order_by="date_of_joining")
    report, created, skipped, failed, no_doj = [], 0, 0, 0, 0
    conflicts = []
    cf_plan = []   # (emp, name, fresh_annual, carry, total) for the override employees
    active_names = {e.name for e in emps}
    for e in emps:
        if not e.date_of_joining:
            no_doj += 1
            report.append((e.name, e.employee_name, "NO_DOJ", {}))
            continue
        doj = getdate(e.date_of_joining)
        ent = entitlements(doj, ys, ye)
        cls = classify(doj, ys)
        report.append((e.name, e.employee_name, cls, dict(ent)))
        for lt, qty in ent.items():
            if only and lt not in only:
                continue
            override = lt == "Annual Leave" and e.name in ANNUAL_CF_OVERRIDES
            if override:
                cf = ANNUAL_CF_OVERRIDES[e.name]
                cf_plan.append((e.name, e.employee_name, qty, cf, flt(qty) + flt(cf)))
            existing = _overlapping(e.name, lt)
            if existing:
                skipped += 1
                conflicts.append((e.name, lt, existing))
                continue
            if dry_run:
                continue
            sp = "alloc2027"
            try:
                frappe.db.savepoint(sp)
                if override:
                    _create_allocation(e.name, lt, qty, carry_forward=0,
                                       extra_cf=ANNUAL_CF_OVERRIDES[e.name])
                else:
                    _create_allocation(e.name, lt, qty,
                                       carry_forward=1 if lt == "Annual Leave" else 0)
                created += 1
            except Exception as ex:
                frappe.db.rollback(save_point=sp)
                failed += 1
                frappe.log_error(message=f"2027 alloc {e.name}/{lt}: {ex}", title="renewal_2027")

    if not dry_run:
        frappe.db.commit()
        frappe.db.set_single_value("HR Settings", "send_leave_notification", prev_notif or 0)
        frappe.db.commit()
        frappe.clear_cache()

    from collections import Counter
    print("classes:", dict(Counter(r[2] for r in report)), "| no_doj:", no_doj, "| total:", len(report))
    print(f"{'would-create' if dry_run else 'created'}~ "
          f"created={created} skipped(overlap)={skipped} failed={failed} conflicts={len(conflicts)}")
    print("--- non-standard (probation / prorated annual / no-doj) ---")
    for name, enm, cls, ent in report:
        if cls != "standard" or ent.get("Annual Leave") != 10:
            print(f"  {name:10} {str(enm)[:22]:22} {cls:9} {ent}")
    if conflicts:
        print("--- overlap conflicts (pre-existing allocation; skipped) ---")
        for emp, lt, existing in conflicts[:30]:
            print(f"  {emp:10} {lt:16} overlaps {existing}")
        if len(conflicts) > 30:
            print(f"  ... +{len(conflicts) - 30} more")
    if not only or "Annual Leave" in only:
        print("--- Annual carry-forward OVERRIDES (fresh + carried = total) ---")
        for emp, enm, fresh, cf, total in sorted(cf_plan):
            print(f"  {emp:10} {str(enm)[:22]:22} fresh={fresh:<4} +cf={cf:<4} = {total}")
        missing = [c for c in ANNUAL_CF_OVERRIDES if c not in active_names]
        if missing:
            print("  WARN override codes not Active/not found (NO allocation):", missing)
        print(f"  override rows planned: {len(cf_plan)} / {len(ANNUAL_CF_OVERRIDES)} listed")
    print("RENEWAL2027_APPLY_END")
    return {"created": created, "skipped": skipped, "failed": failed,
            "conflicts": len(conflicts), "total": len(report),
            "overrides": len(cf_plan)}


def scheduled_run():
    """Fired by the Jan-1 scheduler job. Annual only, so carry-forward is
    computed against final 2026 balances. Date-guarded so it can never run
    before 2027 even if the scheduler misfires; overlap guard prevents any
    duplicate allocation if it runs more than once."""
    from frappe.utils import getdate, nowdate
    today = getdate(nowdate())
    if today < getdate(FROM_DATE):
        print(f"renewal_2027.scheduled_run: {today} is before {FROM_DATE} — skipping")
        return {"skipped_reason": "before 2027"}
    summary = apply(dry_run=False, only=["Annual Leave"])
    frappe.log_error(message=f"2027 Annual scheduled run on {today}: {summary}",
                     title="renewal_2027_scheduled")
    return summary
