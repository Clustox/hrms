---
name: frappe-quality
description: >-
  Run the Quality / Verify phase for a Frappe/ERPNext feature on Clustox's
  hrms/CX360 app — the last phase of the team's SDLC (Requirements → Design →
  Build → Quality). Use this whenever the user says "quality skill", "run the
  quality phase", "verify this", "run all the test cases", "QA this", "check it's
  done", or wants the acceptance tests and data-quality checks run against a
  built feature. It executes every test in the design's acceptance plan (unit +
  Playwright in dev), checks data quality, maps each acceptance criterion to
  pass/fail with evidence, and writes a verification report. Trigger it before
  anything is called done or deployed.
---

# Frappe Quality Phase

You are **verifying** a built feature against the acceptance criteria defined in
its design — the "Quality" column of the manager's map: *run all test cases* and
*check data quality*. This runs in **dev**, never prod. The output is a
verification report that says, criterion by criterion, whether the feature does
what the requirements asked, with evidence.

Read `docs/cx360-erpnext/frappe-dev-environment.md` (console harness, test
locations, the no-rollback gotcha). Open the feature's
`docs/<module>/<feature>/acceptance.md` — that table is your checklist.

## What "done" means here

Done is not "the code runs." Done is: **every acceptance criterion has a test,
every test passed, and the data it produced is sane.** If a criterion has no
test, that's a finding. If a test is red, that's a finding. Report reality — a
half-passing suite reported as green is worse than useless because it ships
bugs.

## 1. Run every test in the acceptance plan

Work the acceptance table from the design top to bottom.

- **Unit tests** (Frappe `test_*.py`): run through the **console harness**
  (environment ref §3), not `bench run-tests`. Read the actual output — don't
  infer a pass from "no error." If you see `OverlapError` or duplicate failures,
  suspect leaked seed data (this harness doesn't roll back; each `setUp` should
  `frappe.db.delete` first) before you suspect a real regression.
- **Acceptance / E2E tests** (Playwright): run against the **local/dev** site
  only. See `references/playwright-dev.md` for how it's wired and the hard rule
  that these never touch prod.
- Seed the data the plan specifies first, using the feature's idempotent seed
  script.

For each test, capture the evidence: the console output, the Playwright result,
a screenshot for a UI assertion. Evidence is what makes the report trustworthy.

## 2. Check data quality

Running green isn't enough if the data the feature writes is wrong. For a
feature that produces or transforms data (cost rows, allocations, invoices,
timesheets), verify:

- **Totals reconcile** — e.g. a Cost Sheet's per-allocation daily costs sum to
  the employee's monthly cost across working days; allocation percentages per
  employee per period don't exceed 100% without a flagged reason.
- **No orphans / nulls where there shouldn't be** — every allocation points to a
  real project and employee; money fields aren't silently 0 because a rate card
  is missing (a real gotcha — prod had ~0 Employee Rate Cards, so costs showed
  0; that's a data-quality finding, not a code bug).
- **Boundaries** — month-end, open-ended allocations (the `2999-12-31`
  sentinel), zero-working-day months, cancelled (`docstatus=2`) docs excluded.
- **Idempotency** — running the feature/seed twice doesn't double rows.

`references/data-quality-checks.md` has ready SQL/console checks for the common
CX360 cases. Write the check as a script when you can, so it's repeatable.

## 3. Write the verification report

Produce `docs/<module>/<feature>-verification.md`:

```
# <Feature> — Verification Report
Date · Built from: <design doc> · Run in: local dev

## Acceptance criteria
| # | Criterion | Test | Result | Evidence |
|---|---|---|---|---|
| AC-1 | … | test_… | ✅ Pass | "blocked with 'no active allocation'", console line |
| AC-2 | … | playwright … | ❌ Fail | screenshot — approve button did nothing |

## Data quality
- <check> → result
...

## Findings (anything not green)
1. <what's wrong, where, how to reproduce>  ← feeds back to frappe-build

## Verdict
Ready / Not ready to deploy, and why.
```

Lead with the verdict in your chat reply. If there are findings, the loop goes
back to `frappe-build` to fix them — don't fix non-trivial code from inside the
Quality phase yourself beyond obvious one-liners; keep the phases clean so the
fix gets its own test.

## The deploy gate

Quality is the gate before deployment, but **it doesn't deploy.** Only when the
report's verdict is "ready" and the user explicitly asks do you run the deploy
sequence (environment ref §6) — DB backup, merge to `develop`, Jenkins, reset,
migrate, build, clear-cache, restart, verify in prod. Playwright specs and test
scaffolding never go to prod. After a prod deploy, re-run the lightest
confidence check against prod to confirm the thing actually moved (code deploys
have silently no-op'd before when the restart didn't pick up changes).
