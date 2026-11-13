# SOW to Invoice — Assumptions & Open Questions

**Siblings:** [`gap-analysis.md`](gap-analysis.md) · [`spec.md`](spec.md) · [`acceptance.md`](acceptance.md)

Settle the open questions before the affected step reaches Build — each one
changes what gets built.

## Native capability check (verified 2026-11-13)

**The approval + notification layer is native Frappe — configuration, not a
build.** Checked against the Frappe source in the running instance
(`apps/frappe/frappe/workflow/...` and `.../email/doctype/notification`):

- **Workflow Transition** has `state` / `action` / `next_state`, **`allowed`**
  (role-gating), **`allow_self_approval`**, **`condition`** (e.g. require a
  rejection reason), and `send_email_to_creator`.
- **Workflow Document State** has **`doc_status`** (0/1/2 mapping), **`allow_edit`**
  per role, **`update_field`/`update_value`** (set a field on entering a state),
  per-state **`send_email`** + email template.
- **Workflow** has `send_email_alert` and an auto-managed `workflow_state_field`.
- **Notification** fires on **event = Value Change** (on `workflow_state`), with
  `condition`, `recipients` (role or doc field), Jinja `subject`/`message`, and
  `channel` = Email / Slack / System Notification.

**Conclusion (manager's challenge was correct):** the "Review → Approve/Reject/
Hold → Notify" machinery is 🟢 native config. The only custom code in the
approval flow is **cross-document side-effects** that `update_field` can't do —
create an RA on requisition approval, update/release the RA on a change request,
generate+snapshot the Cost Sheet on approval (see `spec.md` §3.3). The earlier
"build the approval layer, ~80% of the effort" framing was wrong and is
corrected across these docs.

## Open questions (need a human answer)

- **OQ-1 — Sales Order reviewer.** The story map puts **Sales (HoS / SE)** on the
  "Review Sales Order → Approve/Reject/Hold" column — i.e. Finance *creates* the
  SO and Sales *reviews* it. But an earlier design decision set the approver to
  **Finance Manager**. These disagree. **Which is correct?** Changes the
  workflow's allowed role and the notification recipients in Step 1.
- **OQ-2 — Cost Sheet artifact.** Confirm the `[Design call]` to **materialise**
  the Cost Sheet into a stored snapshot doc on approval, versus keeping it a live
  report that's merely flagged "approved." Affects Step 5's data model.
- **OQ-3 — Project Budget scope.** Restore the **full** retired Project Budget
  doctype (resource lines, other costs, budgeted profit), or a **thin** version
  (project_value + budgeted_cost/profit only)? Affects Step 2 effort.
- **OQ-4 — Billing rate source.** Assumed: billed timesheet uses the **Sales
  Order / allocation rate**; cost uses the **Employee Rate Card** (per the
  earlier decision). Confirm this still holds.

## Assumptions (made to keep moving; correct me if wrong)

- Every "Notify / Send email to X" story is a stock **Notification** record, not
  a bespoke email.
- **Month-End Billing Run** is one document per month that gathers the month's
  billable projects — not one per project.
- **SOW** stays an external attachment on the Sales Order; there is no custom SOW
  doctype (consistent with the earlier hybrid-migration).
- The existing `timesheet_hooks.py` capacity/allocation rules remain in force —
  billable time needs an active Resource Allocation even inside the new
  month-end flow.
