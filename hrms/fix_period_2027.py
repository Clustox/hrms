"""One-off prod fix: the 2026 Leave Period (HR-LPR-2026-00001) was set to end
2027-01-31, which made Frappe's max-allocation check group 2027 allocations into
the 2026 period and reject them (7+7 > max 7). Shorten it to 2026-12-31 and
create a proper 2027 period so each year's allocations are capped independently.

Reversible: to undo, set HR-LPR-2026-00001.to_date back to 2027-01-31 and delete
the created 2027 period.

  bench --site hrms.localhost execute hrms.fix_period_2027.run
"""
import frappe

OLD_PERIOD = "HR-LPR-2026-00001"
OLD_TO_EXPECTED = "2027-01-31"
NEW_TO_FOR_2026 = "2026-12-31"
P2027_FROM, P2027_TO = "2027-01-01", "2027-12-31"
COMPANY = "Clustox"


def run():
    frappe.flags.mute_emails = 1
    cur = frappe.db.get_value("Leave Period", OLD_PERIOD, ["from_date", "to_date"], as_dict=True)
    print("period_before:", OLD_PERIOD, dict(cur))
    if str(cur.to_date) == OLD_TO_EXPECTED:
        frappe.db.set_value("Leave Period", OLD_PERIOD, "to_date", NEW_TO_FOR_2026, update_modified=False)
        frappe.db.commit()
        print("shortened 2026 period to", NEW_TO_FOR_2026)
    elif str(cur.to_date) == NEW_TO_FOR_2026:
        print("2026 period already shortened — skipping")
    else:
        raise RuntimeError(f"unexpected 2026 period to_date={cur.to_date}; aborting")

    existing = frappe.db.get_value(
        "Leave Period", {"from_date": P2027_FROM, "to_date": P2027_TO}, "name")
    if existing:
        print("2027 period exists:", existing)
    else:
        doc = frappe.new_doc("Leave Period")
        doc.from_date, doc.to_date, doc.company, doc.is_active = P2027_FROM, P2027_TO, COMPANY, 1
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        print("2027 period created:", doc.name)

    for p in frappe.get_all("Leave Period", fields=["name", "from_date", "to_date"], order_by="from_date"):
        print("  period:", p.name, p.from_date, "->", p.to_date)
