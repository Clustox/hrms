# Clustox Frappe — Engineering Environment & Conventions

Shared reference for the Frappe SDLC skills (`frappe-design`, `frappe-build`,
`frappe-quality`, `frappe-migration-plan`, `frappe-migration-run`). Read the
section you need; don't read the whole file unless you're new to this app.

This is the ground truth for *how* work gets built, tested, and shipped on
Clustox's Frappe/ERPNext HR instance. It deliberately contains no passwords,
server IPs, or secrets — those live with the team, not in git.

---

## 1. The app layout

- **App:** `hrms` (Frappe HR). Our custom work lives in the **`CX360`** module at
  `hrms/cx360/`.
- **Stance:** hybrid. Lean on **stock ERPNext** for the backbone (Sales Order,
  Project, Timesheet, Activity Cost rate card, Sales Invoice, Customer, Item,
  Payment Terms) and add a **thin custom layer** in CX360 only where stock
  can't express the requirement. When in doubt, configure stock before you
  build custom — that's the single most important design instinct here.
- **Key CX360 pieces already built:** Resource Allocation (`resource_allocation`),
  Employee Rate Card (`employee_rate_card`), the Cost Sheet report
  (`report/cost_sheet`), `cost_sheet.py` cost helpers, the commission engine,
  and timesheet hooks (`timesheet_hooks.py`).

## 2. Local development (where you build and test)

- Local bench runs in Docker Desktop as container **`docker-frappe-1`**, site
  **`hrms.localhost`**. The repo is bind-mounted into the container at
  `/workspace`, so edits on disk are live inside the container.
- **The container name is the same locally and in prod.** A bare `docker ...`
  command hits your **local** container; `ssh <box> docker ...` hits **prod**.
  Never run a prod deploy command thinking you're local or vice-versa.
- Local test admin login is `Administrator`; the password is a localhost-only
  throwaway — ask the team or check your local setup, don't hard-code it into
  files or commits.

## 3. Running Python / console (the test harness)

`bench run-tests` is **broken** in this setup. Run tests and ad-hoc Python
through the **console harness** instead:

```bash
docker exec -i docker-frappe-1 /home/frappe/frappe-bench/env/bin/bench \
  --site hrms.localhost console
```

Two gotchas that will waste an hour if you don't know them:

1. **The console buffers multi-line blocks.** A `for`/`if`/`def` block pasted
   over several lines can hang or mis-execute. Write **flat, one-statement
   lines** (list comprehensions instead of loops where you can), or load a
   `.py` file with `frappe.get_file_json` / `exec(open(...).read())`.
2. **`FrappeTestCase` does not roll back per test here, and `tearDownClass`
   commits.** So test data *accumulates* across tests and runs. Every `setUp`
   must start by clearing its own fixtures with `frappe.db.delete("Doctype",
   {...})` so the test starts from a known-clean state. If you see
   `OverlapError` or duplicate-row failures, suspect leaked data before you
   suspect your code.

## 4. Frappe conventions that bite

- **Whitelisted methods need type annotations on every arg**, or Frappe raises
  `FrappeTypeError: missing type annotation`. Use
  `def get_x(employee: str, on_date: str | None = None):`.
- **Query Report Link columns:** if a column's `fieldname` isn't a real field
  on the report's `ref_doctype`, Frappe calls `getdoctype()` with an empty
  doctype → **500 error**. Make such columns `Data`, not `Link`.
- **Submittable docs** use `docstatus` 0 = Draft, 1 = Submitted, 2 = Cancelled.
- **Fixtures:** `hrms/fixtures/custom_field.json` records with an empty
  `doctype` or empty `modified` break `sync_fixtures` on migrate. Every record
  needs `"doctype": "Custom Field"` and a real `modified` timestamp.
- **Approvals, notifications, state:** prefer the stock **Workflow** doctype
  (with a `workflow_state` field) and the stock **Notification** doctype over
  hand-rolled status fields and ad-hoc emails. You get transitions,
  permissions, and an audit trail for free.

## 4b. Native capabilities — configure, don't build

The most expensive mistake on this app is hand-building something Frappe already
does as configuration. **Before tagging any requirement as custom work, check
this list** — if it's here, it's 🟢 native config, not a 🔴 build:

| Need | Native capability | Notes |
|---|---|---|
| Approval flow (Submit → review → Approve/Reject/Hold) | **Workflow** doctype | States, role-gated transitions (`allowed`), `allow_self_approval`, `docstatus` mapping, per-state `allow_edit`, `update_field` on a state, per-transition `condition` (e.g. require a reason). Auto-manages `workflow_state`. |
| Email / Slack / in-app alert on an event | **Notification** doctype | event = New/Save/Submit/**Value Change**/Days Before-After/etc.; `condition`; recipients by role or doc field; Jinja templates. |
| Low-code server logic on an event | **Server Script** | Runs on doc events or as API/scheduler without app deployment. |
| Field-level UI behaviour | **Client Script** | Per-doctype JS, no build step. |
| Add/alter fields on any doctype | **Custom Field** / **Property Setter** | Via fixtures; no doctype code. |
| A public/internal data-entry form | **Web Form** | Maps to a doctype. |
| Tabular reporting | **Report Builder** / **Query Report** | Script Report only when you need computed rows. |
| Assign a doc to a user with a to-do | **ToDo / Assignment** | `_assign`, assignment rules. |

**The approval + notification layer is the headline case:** "Review → Approve /
Reject / Hold → Notify" is Workflow + Notification config end to end. The only
custom code is a transition side-effect that touches **another** document (native
`update_field` only sets a field on the *same* doc) — then use a Server Script
or a `doc_events` handler keyed on `workflow_state`.

## 5. Where documents and tests live

- **Design docs:** per-feature folder `docs/<module>/<feature>/` holding
  `gap-analysis.md`, `spec.md`, `assumptions.md`, `acceptance.md`. Worked
  example: `docs/cx360-erpnext/sow-to-invoice/`.
- **Verification reports:** `docs/<module>/<feature>-verification.md`.
- **Migration docs:** `docs/migrations/<source>-migration-plan.md` and
  `-migration-report.md`.
- **Unit tests:** next to the code, Frappe-style
  `hrms/cx360/doctype/<dt>/test_<dt>.py`.
- **Acceptance / E2E tests (Playwright):** `tests/acceptance/` — **dev only,
  never deployed to prod.**
- **PII:** `.employee_import/` holds real employee data and is gitignored.
  **Never commit it** and never paste its contents into a doc.

## 6. Deployment (only when the user explicitly asks to deploy)

Design/Build/Quality all happen in **local/dev**. Shipping to prod is a
separate, deliberate step. When asked to deploy:

1. Back up the prod DB first.
2. Merge the change into `develop` and push. (Creating PRs via the API is
   currently blocked for both gh accounts — use the Bitbucket/GitHub web UI or
   a direct push that the user has authorized.)
3. Jenkins fetches the push into the box's `origin/develop` ref. The box's own
   SSH key can't fetch, so rely on Jenkins for that step.
4. On the box: `sudo git -C /opt/app/hrms reset --hard origin/develop` →
   `bench migrate` → `bench build` → `bench clear-cache` →
   `docker restart docker-frappe-1` → verify.
5. **`clear-cache` is mandatory after any `hooks.py` change**, or the new hooks
   won't load. Watch for the Werkzeug auto-reloader holding the old code —
   a container restart is the reliable way to pick up changes.
6. Never deploy Playwright specs or test scaffolding to prod.

Commit attribution for this repo ends messages with
`Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`.
