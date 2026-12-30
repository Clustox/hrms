# Idempotent loader pattern

A scripted loader beats the Data Import UI when there are transforms: it's
repeatable, testable, and safe to re-run. The core idea is **upsert on the
natural key** so running twice is a no-op.

## Shape

```python
import frappe

def run(path, dry_run=True, batch="mig-2026-11"):
    rows = read_rows(path)                 # your reader; read as text, then clean
    loaded, rejects = 0, []
    for raw in rows:
        clean, reason = transform(raw)     # apply the mapping table's rules
        if reason:                         # missing/ambiguous per the plan
            rejects.append((raw, reason))
            continue
        upsert("Employee", key={"employee_number": clean["employee_number"]},
               fields=clean, batch=batch)
        loaded += 1
    if not dry_run:
        frappe.db.commit()
    else:
        frappe.db.rollback()               # dev dry-run leaves nothing behind
    log_rejects(rejects, batch)
    return {"loaded": loaded, "rejected": len(rejects), "source": len(rows)}

def upsert(doctype, key, fields, batch):
    name = frappe.db.exists(doctype, key)
    doc = frappe.get_doc(doctype, name) if name else frappe.new_doc(doctype)
    doc.update(fields)
    doc.flags.migration_batch = batch      # tag so a batch can be found/undone
    doc.save(ignore_permissions=True) if name else doc.insert(ignore_permissions=True)
```

## Rules that keep it safe

- **Natural key** from the plan decides insert vs. update. No key → don't run.
- **Tag every doc with the batch** (a custom field or a known field) so you can
  query or unwind a bad batch: `frappe.get_all(dt, {"migration_batch": batch})`.
- **Parents before children.** Run the department/designation/customer/project
  loaders before the employee/allocation loaders, or links won't resolve.
- **Chunk + commit** for large volumes (e.g. every 500 rows) so a failure
  mid-run doesn't roll back hours of work — but keep each chunk idempotent.
- **Console harness:** drive the loader through the dev console (flat
  statements) or `exec(open(path).read())`; it doesn't roll back between runs, so
  your dry-run `rollback()` is what keeps dev clean.

## Reject log

Write rejects to a file (gitignored — it contains source PII) with the row
identifier and the reason. The report reconciles `loaded + rejected == source`;
the log is the evidence. Never drop a row without a logged reason.

## Undo

To unwind a batch: fetch by the batch tag and delete (or cancel, for submittable
docs) in reverse dependency order (children before parents). Test the undo in
dev before you ever need it in prod.
