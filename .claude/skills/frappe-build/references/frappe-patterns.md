# Frappe / CX360 copy-ready patterns

Snippets that match how this app is already built. Adapt names; keep the shapes.

## Whitelisted method (type annotations are mandatory)

```python
import frappe

@frappe.whitelist()
def get_suggested_rates(employee: str, project: str, on_date: str | None = None):
    """Called from the client form. Every arg MUST be annotated or Frappe
    raises FrappeTypeError at call time."""
    cost = frappe.db.get_value("Employee Rate Card",
        {"employee": employee}, "hourly_cost")
    return {"cost_rate": cost}
```

## Validation / hook on a doctype

```python
class ResourceAllocation(Document):
    def validate(self):
        self._check_dates()
        self._check_total_allocation()

    def _check_dates(self):
        if self.end_date and getdate(self.end_date) < getdate(self.start_date):
            frappe.throw(_("End date can't be before start date"))
```

Open-ended ranges: use a sentinel far-future date (the RA code uses
`OPEN_END = "2999-12-31"`) rather than null-handling everywhere.

## Document-event hook (hooks.py) — remember clear-cache after editing

```python
# hooks.py
doc_events = {
    "Timesheet": {
        "validate": "hrms.cx360.timesheet_hooks.check_hours_cap",
    },
}
```

Pattern for the handler: group work by (project, month), `frappe.throw` to block
a billable violation, `frappe.msgprint(..., indicator="orange")` for a soft
internal/bench warning. See `hrms/cx360/timesheet_hooks.py` for the real one.

## Approval workflow (stock Workflow doctype)

Define as a fixture / via the UI, not ad-hoc fields. States:
`Draft → Pending Review → Approved | Rejected | On Hold`. Each transition's
"Allowed" field is the reviewer **Role** for that step. Add a `workflow_state`
Select field to the doctype. Require a reason on Reject/Hold via a
`before_transition` check.

## Notification (stock Notification doctype)

Document-event notification, triggered on the workflow state change, recipient =
a role or a doc field (e.g. `owner`, the initiator). Keep the message short and
templated; don't send mail from Python unless a Notification can't express it.

## Query Report column types

```python
# report .py — columns
{"label": "Department", "fieldname": "department", "fieldtype": "Data", "width": 160}
# NOT "Link"/"options": "Department" unless `department` is a real field on
# ref_doctype — otherwise getdoctype() 500s.
```

## Unit test skeleton (console-harness friendly)

```python
import frappe
from frappe.tests.utils import FrappeTestCase

class TestResourceAllocation(FrappeTestCase):
    def setUp(self):
        # THIS HARNESS DOES NOT ROLL BACK — start clean every time.
        frappe.db.delete("Resource Allocation", {"project": "_Test PSA Project"})

    def test_blocks_billable_without_allocation(self):
        # arrange seed (idempotent), act, assert with real expected values
        ...
```

Run it:

```bash
docker exec -i docker-frappe-1 /home/frappe/frappe-bench/env/bin/bench \
  --site hrms.localhost run-tests --module \
  hrms.cx360.doctype.resource_allocation.test_resource_allocation
```

If `run-tests` misbehaves, drive the test class directly from the **console**
(flat statements), reading output as you go.

## Idempotent seed script

```python
# hrms/cx360/seed_<feature>.py
def run():
    _ensure("Project", "_Test PSA Project", {"project_name": "_Test PSA Project"})

def _ensure(doctype, name, fields):
    if frappe.db.exists(doctype, name):
        return frappe.get_doc(doctype, name)
    doc = frappe.get_doc({"doctype": doctype, "name": name, **fields})
    doc.insert(ignore_permissions=True)
    return doc
```
