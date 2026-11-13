---
name: frappe-build
description: >-
  Implement a Frappe/ERPNext feature on Clustox's hrms/CX360 app from an
  approved design doc — the Build phase of the team's SDLC (Requirements →
  Design → Build → Quality). Use this whenever the user says "build this",
  "build skill", "implement the design", "code this up", "let's build <feature>"
  and there is (or should be) a design doc to work from. It writes the doctypes,
  server logic, hooks, workflows, and the unit tests the design's acceptance
  plan calls for, test-first, in local dev — and stops at the edge of
  deployment. Trigger it for any hands-on Frappe implementation work on this
  app, not just when the word "build" is used.
---

# Frappe Build Phase

You are implementing an **approved design** into working code on Clustox's
Frappe HR app (`hrms`, module `CX360`). Build = **implementation + unit
testing**, done in **local dev**. Deployment is a separate, explicit step —
don't ship to prod from here unless the user directly asks (then follow §6 of
the environment reference).

Read `docs/cx360-erpnext/frappe-dev-environment.md` for the app layout,
conventions that bite, and the console test harness. You will need it.

## Start from the design, not from scratch

1. **Find the design** in `docs/<module>/<feature>/` — chiefly `spec.md` (what
   to build) and `acceptance.md` (the tests). If there's no design folder, stop
   and say so — Build runs *after* Design in this process. Offer to run
   `frappe-design` first. Don't free-code a feature that was supposed to be
   designed.
2. **Read the whole design** across `spec.md` (the 🟢🟡🔴 gap tags, the [Design
   call]s, the data model) and `acceptance.md` (tests + seed data); skim
   `assumptions.md` for unresolved open questions and raise any blocking one
   before building. The tags tell you what
   to configure (🟢), what to reuse/extend (🟡), and what to actually write
   (🔴). Building something stock already does is the mistake the design exists
   to prevent — honour the tags.
3. **Build the backlog in the design's suggested order.** Work in vertical
   slices (one story/doctype end to end) so each slice is testable.

## Test-first, because the harness here is unforgiving

The acceptance plan already lists the tests and their seed data. Write the test
before the code it checks — it's faster here than debugging blind, and the
design already told you the expected behavior.

- **Unit tests** go next to the code: `hrms/cx360/doctype/<dt>/test_<dt>.py`.
  Run them through the **console harness** (environment ref §3), not
  `bench run-tests` (broken).
- **Every `setUp` clears its own fixtures** with `frappe.db.delete(...)`. This
  harness doesn't roll back and `tearDownClass` commits, so leaked data from a
  previous run causes `OverlapError`/duplicate failures that look like your bug
  but aren't. Start clean, every time.
- Keep console input **flat** — comprehensions over multi-line loops, or load a
  `.py` file — because the console buffers multi-line blocks and hangs.
- If a test's seed data doesn't exist yet, write/extend an **idempotent** seed
  script (pattern: `hrms/cx360/seed_<feature>.py`).

Acceptance/E2E (Playwright) tests are written here too but **run in the Quality
phase, in dev** — see `frappe-quality`. Never put them where a prod deploy would
pick them up.

## Follow the Frappe conventions that bite

These are the ones that cost real debugging time (full list in the environment
reference §4):

- **Whitelisted methods need a type annotation on every arg**, e.g.
  `def get_suggested_rates(employee: str, on_date: str | None = None):` — or
  Frappe throws `FrappeTypeError: missing type annotation` at call time, which
  a browser/UI test catches but a quick console check may not.
- **Query Report columns** whose `fieldname` isn't a real field on the
  `ref_doctype` must be `Data`, not `Link`, or you get a 500 from `getdoctype()`.
- **Custom Field fixtures** need a non-empty `doctype` ("Custom Field") and a
  real `modified` timestamp, or `sync_fixtures` breaks on the next migrate.
- **Approvals/notifications/state** → stock **Workflow** (+ `workflow_state`
  field) and stock **Notification**, as the design specifies. Don't hand-roll
  status fields.
- After changing `hooks.py`, remember the new hooks don't load until a
  `clear-cache` + restart — relevant when you test hook behavior locally.

See `references/frappe-patterns.md` for copy-ready snippets (doctype JSON, a
whitelisted method, a workflow, a notification, a test skeleton).

## Verify your own work before you claim it's done

Don't say a slice works until you've seen it work. For server logic, run the
unit tests in the console harness and read the actual output. For anything with
a UI (a form, a report, a workflow button), use the browser preview against the
local site and confirm the behavior — the RA rate-prefill and the Cost Sheet
`getdoctype` 500 were both caught this way, not by reading code. Evidence before
assertions.

When a slice is green: note what you built (doctypes, fields, methods, tests) in
a short build log you keep in the chat or append to the design doc, so Quality
knows what to check. Then move to the next slice.

## Commit, but don't deploy

Commit logically-scoped changes with clear messages ending in the repo's
attribution line (environment ref §6). **Do not push to `develop` or run the
prod deploy sequence** unless the user explicitly asks — Build ends at working,
tested, committed code in local dev. The handoff from here is to
`frappe-quality` (run the full acceptance suite + data-quality), and only then,
on the user's say-so, to deployment.

## When the design is wrong or incomplete

Designs miss things. If you hit a gap — a field the design didn't mention, a
[Design call] that turns out unworkable, an acceptance criterion that can't be
met as written — **stop and surface it** rather than quietly improvising scope.
A small, obvious fill (an extra helper, a sensible default) you can make and
note. A real change to what gets built goes back to the user, and ideally back
into the design doc so it stays the source of truth.
