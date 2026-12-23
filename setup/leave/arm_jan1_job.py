"""Create (idempotently) the Jan-1 scheduled job that runs the 2027 Annual
allocation. Cron 0 1 1 1 * = 01:00 on 1 January (site timezone, Asia/Karachi),
after 2026 has closed. scheduled_run is Annual-only, date-guarded and idempotent
(overlap guard), so firing early or twice is harmless.

  bench --site hrms.localhost execute hrms.arm_jan1_job.run

To remove after it has run: delete the Scheduled Job Type, or set stopped=1.
"""
import frappe

METHOD = "hrms.renewal_2027.scheduled_run"
CRON = "0 1 1 1 *"  # 01:00 on Jan 1


def run():
    existing = frappe.db.get_value("Scheduled Job Type", {"method": METHOD}, "name")
    if existing:
        doc = frappe.get_doc("Scheduled Job Type", existing)
        doc.frequency = "Cron"
        doc.cron_format = CRON
        doc.stopped = 0
        doc.create_log = 1
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        print("updated existing Scheduled Job Type:", existing)
    else:
        doc = frappe.new_doc("Scheduled Job Type")
        doc.method = METHOD
        doc.frequency = "Cron"
        doc.cron_format = CRON
        doc.create_log = 1
        doc.stopped = 0
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        print("created Scheduled Job Type:", doc.name)

    row = frappe.db.get_value(
        "Scheduled Job Type", {"method": METHOD},
        ["name", "method", "frequency", "cron_format", "stopped", "create_log"], as_dict=True)
    print("job:", dict(row))
