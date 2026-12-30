# Playwright acceptance tests — dev only

Acceptance / E2E tests exercise the real UI (forms, workflow buttons, report
filters, approvals) that unit tests can't reach. On this app they run against
the **local/dev** Frappe site and **never** against prod.

## The hard rule

- Specs live in `tests/acceptance/`. They are **dev-only** and must never be
  deployed. The prod deploy sequence explicitly excludes test scaffolding —
  keep it that way. Shipping a spec that logs in and clicks "Approve" against
  prod data is how you corrupt real records.
- Point the base URL at the **local** site (`http://hrms.localhost` via the
  local `docker-frappe-1`), using the local throwaway admin login — never prod
  credentials or a prod URL.

## Wiring

- Use the built-in browser preview against the local site to drive and verify
  flows interactively while you develop the spec, then codify the steady steps
  as a Playwright spec so Quality can re-run them headlessly.
- Log in once, reuse storage state. Seed the data the acceptance plan names
  (idempotent seed script) before the run so assertions have known rows.
- Assert on **outcomes a user sees**: the workflow state badge changed to
  "Approved", the notification appeared, the report row shows 4.55, the submit
  was blocked with the expected message. Not on internal implementation.

## What to capture

For each spec, save evidence for the verification report: the pass/fail, and a
screenshot at the asserting moment for anything visual. A green Playwright run
with no captured evidence is hard for a reviewer (or the manager) to trust.

## When a flow can't be scripted reliably

Some one-off or flaky UI flows are faster to verify by hand in the browser
preview than to harden into a spec. That's fine — do it live, capture the
screenshot, and record it in the report as a manual check. Don't let a flaky
spec block the phase; note it as tech debt for later.
