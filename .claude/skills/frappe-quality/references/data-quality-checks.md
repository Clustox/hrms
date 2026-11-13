# Data-quality checks (CX360)

Ready-to-run checks for the data this app produces. Run them in the console
harness (flat statements) or as a small script. Adapt filters to the feature.

## Cost / allocation reconciliation

- **Daily costs sum to monthly cost.** For an employee in a month, the sum of
  per-allocation daily costs across working days should equal that employee's
  monthly cost (monthly ÷ working days, split by allocation %). A mismatch means
  the working-day count or the split is wrong.
- **Allocation ≤ 100% per employee per period** unless a row is flagged
  bench/over-capacity with a reason. Query Resource Allocation grouped by
  employee over overlapping date ranges.
- **Rate card present.** Every employee with cost rows has an Employee Rate
  Card effective on that date. Missing card → cost silently 0. This is a
  data-quality **finding**, report it:

```sql
SELECT ra.employee
FROM `tabResource Allocation` ra
LEFT JOIN `tabEmployee Rate Card` erc ON erc.employee = ra.employee
WHERE erc.name IS NULL AND ra.status = 'Active';
```

## Referential integrity

- No allocation/timesheet/cost row points at a missing project or employee.
- Cancelled docs (`docstatus = 2`) are excluded from totals and reports.
- Child-table rows have a valid parent.

## Boundaries

- **Open-ended allocations** use the `2999-12-31` sentinel and behave correctly
  at month boundaries (not counted as "ended").
- **Zero-working-day** months don't divide-by-zero.
- **Month-end** timesheet/cost runs include the last day.

## Idempotency

- Run the feature or seed twice; row counts don't double. If they do, the insert
  isn't keyed on a natural unique constraint — finding for Build.

## Reporting

Each check → one line in the report's **Data quality** section: what you
checked, the query/script, and the result (pass, or the failing rows). For a
failure, give enough to reproduce so `frappe-build` can fix it with a test.
