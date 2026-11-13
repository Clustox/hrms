---
name: frappe-migration-run
description: >-
  Execute an approved data migration into Clustox's Frappe/ERPNext hrms app and
  verify data quality — the build+verify phase of a data migration. Use this
  whenever the user says "run the migration", "do the data migration", "execute
  the import", "load the data", "import the <employees/customers/projects>" and
  there is a migration plan to follow. It runs the load idempotently (dry-run in
  dev first), logs rejects, then checks the data-quality acceptance criteria from
  the plan and reports pass/fail. It loads only what the plan specifies and never
  touches prod without an explicit go-ahead.
---

# Frappe Migration — Execution Phase

You are **executing a planned migration** into Clustox's Frappe HR app (`hrms`,
module `CX360`) and proving the result is clean. This runs after
`frappe-migration-plan`. If there's no plan, stop and make one first — an
unplanned import against real data is how duplicates and orphans get created at
scale.

Read `docs/cx360-erpnext/frappe-dev-environment.md` (conventions, console
harness, PII rule) and the migration plan
(`docs/migrations/<source>-migration-plan.md`) — the mapping table, the natural
keys, the order, and the data-acceptance criteria are your spec.

## Non-negotiables

- **Dev first, always.** Run the whole thing against the local/dev site, verify,
  and only touch prod when the user explicitly says go — and back up the prod DB
  before you do (environment ref §6).
- **Idempotent upserts keyed on the plan's natural key.** Re-running must not
  duplicate. If you can't key it, you can't safely run it — go back to the plan.
- **PII stays out of git.** Source files live in a gitignored working dir; never
  commit them, never echo their contents into committed docs or external calls.
- **Nothing vanishes.** Every source row is either loaded or in the **reject
  log** with a reason. A silent drop is a data-loss bug.

## 1. Load in the plan's order

Parents before children (departments, designations, customers, projects →
employees, allocations), so links resolve. Prefer a **scripted loader**
(`frappe.get_doc` with upsert on the natural key) over the UI Data Import tool
when there are transforms — it's repeatable and testable. `references/loader.md`
has the idempotent loader pattern, chunking, and reject logging.

Apply the transforms exactly as the mapping table specifies. Where a value is
missing or ambiguous and the plan said "flag, don't guess" — reject the row with
a reason; don't invent a value to make the row load.

## 2. Dry-run and read what happened

Run against dev. Then actually look:

- counts loaded vs. rejected vs. source total;
- the reject log — are the rejects the expected messy rows, or did a transform
  bug reject good data?
- spot-check a handful of loaded docs in the UI/console against the source.

If the dry-run surprises you, fix the loader and re-run (idempotency makes this
safe) before going further. Don't push a load you don't understand.

## 3. Verify data quality against the plan's acceptance criteria

This is the "test data quality" half. Work the plan's acceptance criteria and
produce numbers, not vibes:

- **Row counts reconcile**: source (minus documented exclusions) = target.
- **Field fidelity**: for a sample of natural keys, every mapped field equals
  the source after transform.
- **Referential integrity**: every link resolves — no child pointing at a
  missing parent.
- **Uniqueness**: the natural key is unique in the target (no dupes).
- **Rejects reconciled**: migrated + rejected = source total, exactly.
- **Re-run safety**: run the load again; counts don't move.

The CX360 data-quality checks in `frappe-quality`'s
`references/data-quality-checks.md` apply here too (orphans, nulls-that-shouldn't-
be, cancelled docs, boundaries). Write each check as a script so it re-runs.

## 4. Report

Produce `docs/migrations/<source>-migration-report.md`: counts (loaded /
rejected / source), the acceptance-criteria table with pass/fail and the actual
numbers, the reject summary (how many, why, where the log is), and a verdict —
**clean / not clean**. Lead with the verdict in chat.

If anything fails, **don't paper over it.** Report the failing rows, fix the
loader or escalate the data question to the user, and re-run. A migration
reported as clean that isn't will surface later as broken reports and wrong
money — far more expensive than a red line in this report now.

## 5. Promoting to prod

Only on the user's explicit go-ahead: back up prod, run the same idempotent
loader against prod, re-run the acceptance checks against prod, and confirm the
counts there. Keep the reject log from the prod run with the report. Never run a
migration script against prod that you haven't first run clean in dev.
