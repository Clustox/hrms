# Acceptance-test plan format

The design phase turns **acceptance criteria into test cases** so that Build
writes them and Quality runs them. This table is its own file —
`docs/<module>/<feature>/acceptance.md`.

## Format

For each acceptance criterion, one row:

| # | Acceptance criterion | Test (Given / When / Then) | Seed data | Kind |
|---|---|---|---|---|
| AC-1 | A timesheet with billable hours and no active allocation is blocked | **Given** employee E has no active Resource Allocation on project P for Nov 2026 **When** a billable timesheet for E on P in Nov is submitted **Then** submission is blocked with "no active Resource Allocation" | 1 employee, 1 project, 0 allocations, 1 timesheet (8h billable) | Unit (`test_timesheet_hooks.py`) |
| AC-2 | Finance Manager approving a budget notifies the initiator | **Given** a budget in Pending Review **When** the FM approves it **Then** state = Approved and the initiator gets the "approved" notification | 1 budget doc (Pending Review), FM user, initiator user | Acceptance (Playwright, dev) |

## Rules

- **Every acceptance criterion gets at least one test.** If a criterion can't be
  tested, it's not an acceptance criterion — rewrite it or drop it.
- **Seed data is concrete.** Name the rows with real-ish values (employee,
  project, rate, dates). The same seed feeds `frappe-build`'s tests and
  `frappe-quality`'s run, so vague seed data ("some employees") costs time
  twice.
- **Pick the right kind:**
  - **Unit** (Frappe `test_*.py`, run via the console harness) for server-side
    logic: validations, calculations, hooks, permission checks, state
    transitions driven by code.
  - **Acceptance / E2E** (Playwright, dev only) for things a user does through
    the UI: a form flow, a workflow button, a report filter, an approval.
- **Deterministic Then.** "Then the cost looks right" is not testable. "Then
  `employee_daily_cost` = 100/22 = 4.55" is.

## Seed-data conventions for this app

- Reuse the existing seed scripts where there is one (e.g.
  `hrms/cx360/seed_sow_to_invoice.py`). If you need a new one, design it
  **idempotent** — safe to run twice — because the test harness here doesn't
  roll back between runs (see the environment reference, §3).
- Costs come from **Employee Rate Card**; billing rate from the **Sales
  Order / allocation rate**. Seed both when a test touches money.
