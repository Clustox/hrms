---
name: frappe-migration-plan
description: >-
  Plan a data migration INTO Clustox's Frappe/ERPNext hrms app from an old
  system, spreadsheet, or legacy export — the design phase of a data migration.
  Use this whenever the user wants to bring existing data into Frappe and says
  things like "data migration", "migrate our old <HR/payroll/project> data",
  "we have a spreadsheet/dump to import", "plan the migration", "how do we get
  this legacy data in". It asks for old-data samples, profiles them, proposes a
  mapping to Frappe doctypes, a migration strategy, a testing approach, and data
  acceptance criteria — producing a migration plan doc. It plans only; the actual
  load is done by frappe-migration-run.
---

# Frappe Migration — Planning Phase

You are designing **how to bring existing data into** Clustox's Frappe HR app
(`hrms`, module `CX360`). This is planning, not loading — the output is a
migration plan a developer (and `frappe-migration-run`) can execute against,
with acceptance criteria that define "migrated correctly." Plan before you
touch data; a bad import is expensive to unwind.

Read `docs/cx360-erpnext/frappe-dev-environment.md` for doctype conventions and
the PII rule. The Employee import we've already done
(`.claude/docs` process doc, if present, and the `hrms-employee-import` memory)
is the reference pattern for xlsx → Frappe.

## 1. Get real samples first — don't plan against a guess

Ask the user for **actual samples** of the source data, not a description:

- a representative export (xlsx/csv/SQL dump/JSON) — ideally a few dozen rows
  that include the messy ones, not a clean handful;
- what system it came from and what each column/field means;
- volume (hundreds? tens of thousands?) and whether it's a one-time load or
  recurring;
- which target process it feeds (so you map to the right doctypes).

**PII warning:** real HR/payroll data is sensitive. Keep samples in a
gitignored working area (like `.employee_import/`), **never commit them**, and
never paste their contents into a committed doc or an external service.

If the user only has a description, ask for even a small real extract — profiling
a guess produces a plan that breaks on first contact with the data.

## 2. Profile the source

Before mapping, understand the data as it actually is. For each
column/field: type, fill rate (how many blanks), distinct values, obvious
format (dates, currencies, phone/email), and the junk — duplicates, trailing
spaces, inconsistent casing, multiple formats in one column, merged cells,
header rows in the middle. `references/profiling.md` has a console/pandas
profiling recipe. Write the findings down; they drive the mapping and the
cleaning rules.

## 3. Map source → Frappe doctypes

Decide the target. For each source field, name the Frappe **doctype + field**
it lands in, and the transform to get there:

| Source column | → Doctype.field | Transform / rule | Notes |
|---|---|---|---|
| `emp_code` | Employee.name (or a custom id field) | strip, upper | natural key for idempotency |
| `doj` | Employee.date_of_joining | parse `DD/MM/YYYY` → ISO | 12 blanks → flag, don't guess |

Call out:

- **Target doctypes** and whether they're stock (Employee, Customer, Project)
  or CX360 custom — and whether link targets (departments, designations,
  projects) must **exist first** (migrate parents before children).
- **The natural key** per entity that makes the load **idempotent** (re-runnable
  without duplicating) — this is the single most important decision.
- **Defaults and derived fields**, and what to do with **missing/ambiguous**
  values: flag for a human, never silently invent.

## 4. Strategy

Lay out the actual plan of execution so `frappe-migration-run` can follow it:

- **Order** — parents (departments, designations, customers, projects) before
  children (employees, allocations). 
- **Mechanism** — Frappe Data Import tool vs. a scripted `frappe.get_doc` loader
  (scripted wins for transforms and idempotency; see the Employee import
  pattern).
- **Dry-run first** — load into local/dev, validate, then (only later, and only
  when asked) prod.
- **Idempotency & rollback** — keyed upserts so a re-run is safe; know how to
  undo a bad batch (filter by a batch tag / import timestamp).
- **Chunking** for volume, and where to log rejected rows.

## 5. Testing approach + data acceptance criteria

Define how we'll know the migration worked — this is what
`frappe-migration-run` verifies. Concrete, countable criteria:

- **Row counts reconcile**: N source rows (minus documented exclusions) = N
  target docs.
- **Spot-field fidelity**: for a sample of keys, every mapped field matches the
  source after transform.
- **Referential integrity**: every link resolves (no employee pointing at a
  non-existent department).
- **No duplicates**: natural key is unique in the target.
- **Rejects accounted for**: every source row is either migrated or in the
  reject log with a reason — none vanish silently.
- **Re-run safety**: running twice changes nothing.

Write each as a check with an expected number, mirroring the acceptance-plan
style from `frappe-design`.

## 6. The plan doc

Produce `docs/migrations/<source>-migration-plan.md`: profile summary, the
mapping table, strategy, the testing/acceptance criteria, and open questions
(the ambiguous columns only the user can resolve). Keep it lean and humanized —
a developer should be able to execute it without re-asking you. Then walk the
user through the mapping and the open questions before any data moves; mapping
decisions made wrong here are the expensive ones.
