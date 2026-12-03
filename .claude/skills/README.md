# Frappe SDLC skills

The team's development process for all Frappe/ERPNext work on this app, as a set
of Claude skills. The process (per the manager's story map):

```
Requirements  →  Design  →  Build  →  Quality
 (you provide)   (skill)    (skill)   (skill)
```

You bring the **Requirements** (story map + acceptance criteria). Then invoke
the skills one phase at a time.

| Say… | Skill | Produces |
|---|---|---|
| "design this" / "gap analysis for X" | `frappe-design` | **Four files** in `docs/<module>/<feature>/`: `gap-analysis.md` (short, one diagram, 🟢🟡🔴 buckets), `spec.md` (detailed dev spec), `assumptions.md` (open questions), `acceptance.md` (test cases). Optional HTML render of the gap analysis. |
| "build this" / "implement the design" | `frappe-build` | Doctypes, server logic, hooks, workflows, **unit tests** — test-first, in local dev. Stops before deploy. |
| "verify this" / "run all test cases" | `frappe-quality` | Runs every acceptance test (unit + Playwright in dev) + data-quality checks, writes a **verification report** with a deploy verdict. |

### Data migration (its own two-step track)

| Say… | Skill | Produces |
|---|---|---|
| "plan the migration" / "we have old data to import" | `frappe-migration-plan` | Source profiling, source→doctype **mapping**, strategy, testing + **data-acceptance criteria**. Plans only. |
| "run the migration" / "load the data" | `frappe-migration-run` | Idempotent load (dry-run in dev first) + reject log, then verifies the data-acceptance criteria, writes a **migration report**. |

### Shared ground

All skills read `docs/cx360-erpnext/frappe-dev-environment.md` — the app layout,
the hybrid stock-vs-custom stance, the console test harness and its gotchas,
Frappe conventions that bite, and the deploy sequence. Keep that file current;
it's the single source of truth the skills lean on.

### Principles baked in

- **Lean, humanized docs** — a junior developer can build from them without
  re-asking; depth goes in an optional `-detail.md`.
- **Configure stock before building custom** — the design phase exists to stop
  over-building what ERPNext already does.
- **Test-first, evidence before "done"** — Quality reports reality, not hope.
- **Dev first; deploy is a separate, explicit step** — and tests never ship to
  prod.
