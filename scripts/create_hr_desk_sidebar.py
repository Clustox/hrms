"""
Create/refresh the curated "HR" Desk Sidebar (Clustox custom Desk "Sidebar" doctype).

These module sidebars are standard=0 DB records maintained in-DB (like Payroll,
Accounts, etc.) — NOT app fixtures. The job-requisition PR accidentally added a
flat, unsectioned "HR" sidebar as a fixture file; that was removed. This script
rebuilds it properly, modeled on the Payroll sidebar structure (top operational
links with icons, then collapsible Reports/Setup/area sections).

Idempotent: deletes any existing "HR" Sidebar and recreates it.

Run on a site:
    bench --site <site> console < scripts/create_hr_desk_sidebar.py
or:
    bench --site <site> execute hrms.scripts.create_hr_desk_sidebar.run   # if importable
"""

import frappe


def _items():
    L = lambda label, lt, to, icon=None, child=0, indent=0: {
        "label": label, "type": "Link", "link_type": lt, "link_to": to,
        "icon": icon, "child": child, "indent": indent, "collapsible": 1,
    }
    S = lambda label, icon: {
        "label": label, "type": "Section Break", "link_type": "DocType",
        "link_to": None, "icon": icon, "indent": 1, "collapsible": 1,
    }
    return [
        # top-level operational links (with icons)
        L("Dashboard", "Dashboard", "Human Resource", "layout-dashboard"),
        L("Employee", "DocType", "Employee", "users"),
        L("Attendance", "DocType", "Attendance", "calendar-check"),
        L("Leave Application", "DocType", "Leave Application", "plane"),
        L("Expense Claim", "DocType", "Expense Claim", "receipt"),
        L("Appraisal", "DocType", "Appraisal", "star"),
        # Recruitment
        S("Recruitment", "user-plus"),
        L("Job Requisition", "DocType", "Job Requisition", child=1),
        L("Job Opening", "DocType", "Job Opening", child=1),
        L("Job Applicant", "DocType", "Job Applicant", child=1),
        L("Job Offer", "DocType", "Job Offer", child=1),
        # Leaves
        S("Leaves", "palmtree"),
        L("Leave Allocation", "DocType", "Leave Allocation", child=1),
        L("Leave Control Panel", "DocType", "Leave Control Panel", child=1),
        L("Leave Block List", "DocType", "Leave Block List", child=1),
        # Reports
        S("Reports", "notepad-text"),
        L("Monthly Attendance Sheet", "Report", "Monthly Attendance Sheet", child=1),
        L("Employee Leave Balance", "Report", "Employee Leave Balance", child=1),
        L("Employee Birthday", "Report", "Employee Birthday", child=1),
        L("Shift Attendance", "Report", "Shift Attendance", child=1),
        L("Employee Information", "Report", "Employee Information", child=1),
        # Setup
        S("Setup", "database"),
        L("Leave Type", "DocType", "Leave Type", child=1),
        L("Expense Claim Type", "DocType", "Expense Claim Type", child=1),
        L("Employment Type", "DocType", "Employment Type", child=1),
        L("Appraisal Template", "DocType", "Appraisal Template", child=1),
        L("Holiday List", "DocType", "Holiday List", child=1),
        L("Settings", "DocType", "HR Settings", "settings", child=1),
    ]


def run():
    items = _items()

    # validate every link target exists; drop (and report) any that don't
    missing = []
    for it in items:
        if it["type"] != "Link" or not it["link_to"]:
            continue
        exists = frappe.db.exists(it["link_type"], it["link_to"])
        if not exists:
            missing.append((it["link_type"], it["link_to"]))
    items = [
        it for it in items
        if it["type"] != "Link" or not it["link_to"]
        or frappe.db.exists(it["link_type"], it["link_to"])
    ]

    if frappe.db.exists("Sidebar", "HR"):
        frappe.delete_doc("Sidebar", "HR", force=1, ignore_permissions=True)

    doc = frappe.get_doc({
        "doctype": "Sidebar",
        "title": "HR",
        "module": "HR",
        "header_icon": "users",
        "standard": 0,
        "items": items,
    })
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    frappe.clear_cache()

    print("HR_SIDEBAR_CREATED name=%s items=%s missing_dropped=%s"
          % (doc.name, len(doc.items), missing))


run()
