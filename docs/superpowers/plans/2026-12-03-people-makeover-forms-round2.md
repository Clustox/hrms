# People Makeover — Form Parity Round 2 (create fields, approver display, attachment, filters) Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Bring the `/hrms_next` create forms to parity with the old HRMS (full Leave + WFH field sets, approver shown to the employee, Expense receipt attachment) and add working status filters to every request list.

**Architecture:** Reuse the data-driven `DocForm`/`DocField` built in round 1. Add `depends_on` evaluation to `DocForm` so conditional fields (half-day) hide correctly, extend the per-doctype `fieldConfig` with ordered create allowlists for Leave Application and Attendance Request (WFH), resolve approvers via existing backend APIs and show them read-only, upload the expense receipt via `hrms.api.upload_base64_file`, and add a reusable status-filter control to the list views.

**Tech Stack:** Vue 3 `<script setup>`, vue-router, Pinia, Tailwind + tokens, Vitest + @vue/test-utils, Playwright (`e2e/_mock.js`). Data via `src/data/call.js`.

**Spec:** `docs/superpowers/specs/2026-12-02-people-pwa-makeover-design.md` + the round-2 feedback 2026-12-03 (leave/WFH fields missing, show approver, expense attachment, filters).

## Global Constraints

- Backend facts (verified on dev): WFH approvers via `hrms.hr.doctype.attendance_request.attendance_request.get_my_approvers` → `{team_lead, team_lead_name, manager, manager_name}`. Leave approver via `hrms.api.get_leave_approval_details` → `{leave_approver, leave_approver_name}`. Attachments via `hrms.api.upload_base64_file(content, filename, dt, dn, fieldname)` (content = base64 **without** the data-URL prefix). Attendance Request has custom `team_lead/team_lead_name/manager/manager_name/total_days/explanation`; Leave Application has `half_day_date/half_day_session` (depend on `half_day`).
- Old-app Leave create field set (ordered): `leave_type, from_date, to_date, half_day, half_day_date, half_day_session, leave_approver, description, follow_via_email, posting_date`. `leave_approver` + `posting_date` read-only; `description` required; `half_day_date/half_day_session` conditional on `half_day`.
- Old-app WFH create field set (ordered): `reason, from_date, to_date, explanation` + read-only approver display `team_lead_name, manager_name`. `explanation` required.
- All data access through `call()`. No merge to develop; dev deploy to `dev-frappe-1` only.
- Unit tests `*.test.js` (vitest `include` is `src/**/*.test.js`); Playwright E2E `*.spec.js` in `e2e/`.
- Commit attribution: `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`.

## Review Focus

- **Half-day conditional fields:** with `half_day` unchecked, `half_day_date`/`half_day_session` must be hidden and NOT sent; checking it reveals them. A `depends_on` that fails to evaluate must default to showing the field, never crash. → Task 1 tests depends_on eval both ways.
- **Approver unresolved:** if `get_my_approvers`/`get_leave_approval_details` returns nulls (no reports_to), the form must still submit and show a graceful "not set" note, not block or crash. → Tasks 2 & 3 test the null-approver render.
- **Attachment optional vs upload failure:** submitting an expense with no file must still create the claim; an upload that fails after the claim is created must surface an error but not lose the claim. → Task 4 tests both.
- **Filter correctness:** selecting a status shows only matching rows and never acts on hidden rows; "All" restores; empty filtered result shows the empty state. → Task 5 tests filter narrowing + empty state.
- **Over-balance leave still blocked:** the data-driven leave form must keep the existing over-balance submit block. → Task 2 test.

---

## File Structure

- Modify `src/components/doc/DocForm.vue` — add `depends_on` evaluation (hide a field whose condition is false; exclude hidden fields from the emitted payload).
- Modify `src/composables/useDoctypeFields.js` — add `fieldConfig` entries for `Leave Application` and `Attendance Request` (WFH create allowlist + relabel + reqd + readOnly + defaults); add a helper `applyConfig(fields, cfg)` that returns the ordered, shaped, relabelled field list.
- Create `src/data/approvers.js` — `leaveApprover(employee)`, `wfhApprovers()`.
- Create `src/components/doc/ApproverNote.vue` — read-only "who approves this" banner.
- Modify `src/components/leave/LeaveRequestForm.vue` — render the leave create fields via `DocForm` (keep balance + working-days summary + over-balance block), show approver.
- Modify `src/components/attendance/RequestForm.vue` — render the WFH create fields via `DocForm`, show team-lead + manager.
- Modify `src/views/Expenses.vue` — add a receipt file input; after insert, upload via `upload_base64_file`; show the expense approver.
- Create `src/components/ui/FilterTabs.vue` — reusable status filter (All/Pending/Approved/Rejected/Cancelled).
- Modify `src/views/Leave.vue`, `src/views/Wfh.vue`, `src/views/Expenses.vue`, `src/views/Attendance.vue` — add the status filter to each list.

---

## Task 1: DocForm `depends_on` + config shaping helper

**Files:** Modify `src/components/doc/DocForm.vue`, `src/composables/useDoctypeFields.js`. Test: `src/components/doc/__tests__/DocForm.test.js`, `src/composables/__tests__/useDoctypeFields.test.js`.

**Interfaces:**
- Produces: `DocForm` hides any field whose `depends_on` is falsy for the current model and omits it from the emitted payload. `applyConfig(fields, cfg) -> field[]` in `useDoctypeFields.js`: filters to `cfg.create` (if set), applies `cfg.relabel`/`cfg.reqd`/`cfg.readOnly`, orders by `cfg.order`.
- `evalDependsOn(expr, model) -> boolean` (exported from `DocForm.vue` or a small util) handling `"eval:doc.half_day"` and bare `"half_day"`; unknown/odd expr → true.

- [ ] **Step 1: Failing tests.**
  - `useDoctypeFields.test.js`: `applyConfig(fields, {create:["b","a"], relabel:{a:"A"}, reqd:["a"], readOnly:["b"]})` returns `[b,a]` in that order with `a.label==="A"`, `a.reqd` truthy, `b.read_only` truthy.
  - `DocForm.test.js`: a field with `depends_on:"eval:doc.half_day"` is NOT rendered when `modelValue.half_day` is falsy and IS rendered when truthy; and when hidden its key is absent from the `submit` payload.
- [ ] **Step 2: Run** `npx vitest run src/components/doc/__tests__/DocForm.test.js src/composables/__tests__/useDoctypeFields.test.js` — Expected: FAIL.
- [ ] **Step 3: Implement** `evalDependsOn` + render guard in `DocForm.vue` and `applyConfig` in `useDoctypeFields.js`.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `feat(makeover): DocForm depends_on + config shaping`.

## Task 2: Data-driven Leave create form + approver

**Files:** Create `src/data/approvers.js`, `src/components/doc/ApproverNote.vue`. Modify `src/components/leave/LeaveRequestForm.vue`. Test: `src/data/__tests__/approvers.test.js`, `src/components/leave/__tests__/LeaveRequestForm.test.js`.

**Interfaces:** Consumes `DocForm`, `useDoctypeFields().load`, `applyConfig`, `fieldConfig("Leave Application")`. Produces: leave form renders the old-app leave field set; `leave_approver` resolved via `leaveApprover(employee)` and shown read-only via `ApproverNote`; over-balance still blocks submit; insert payload includes the shaped fields + `employee`.

- [ ] **Step 1: Failing tests.** `approvers.test.js`: `leaveApprover("E1")` calls `hrms.api.get_leave_approval_details` and returns `{name, approverName}`. `LeaveRequestForm.test.js` (mount, mock call): the form shows the resolved approver name; an over-balance range disables submit; submitting sends a Leave Application insert with `leave_type/from_date/to_date/description` and does NOT send `half_day_date` when `half_day` is off.
- [ ] **Step 2: Run** the two specs — Expected: FAIL.
- [ ] **Step 3: Implement** `approvers.js`, `ApproverNote.vue`, rewire `LeaveRequestForm.vue` (keep balance cards + working-days summary).
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `feat(makeover): data-driven leave form + approver shown`.

## Task 3: Data-driven WFH create form + approvers

**Files:** Modify `src/components/attendance/RequestForm.vue`. Test: `src/components/attendance/__tests__/RequestForm.test.js`.

**Interfaces:** Consumes `DocForm`, `applyConfig`, `fieldConfig("Attendance Request")` (WFH variant — NOT the punch variant), `wfhApprovers()` (Task 2's `approvers.js`). Produces: WFH form renders `reason/from_date/to_date/explanation`, shows `team_lead_name` + `manager_name` via `ApproverNote`, inserts Attendance Request with `reason` default "Work From Home".

- [ ] **Step 1: Failing test.** mount: the form shows both approver names from a mocked `get_my_approvers`; submitting sends an Attendance Request insert with `reason`, `from_date`, `to_date`, `explanation`, `employee`.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement.** Keep the existing `defaultReason` prop so the Attendance day-request reuse still works.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `feat(makeover): data-driven WFH form + approvers shown`.

## Task 4: Expense receipt attachment + approver

**Files:** Modify `src/views/Expenses.vue`. Test: `src/views/__tests__/Expenses.test.js` (create if absent) or `e2e/expenses.spec.js`.

**Interfaces:** Consumes `call`, `upload_base64_file`. Produces: a receipt file input; on submit, insert the Expense Claim, then if a file is chosen, `call("hrms.api.upload_base64_file", { content, filename, dt:"Expense Claim", dn:name, fieldname:"attach_receipt"? })` with base64 sans data-URL prefix; show the expense approver name.

- [ ] **Step 1: Failing test** (unit mount, `call` mocked, a fake File via a small base64 stub): choosing a file and submitting calls insert then `upload_base64_file` with `dt:"Expense Claim"` and the returned claim name; submitting WITHOUT a file calls insert only (no upload) and still succeeds.
- [ ] **Step 2: Run** — Expected: FAIL.
- [ ] **Step 3: Implement** the file input + `fileToBase64` helper (strip the `data:*;base64,` prefix) + upload-after-insert with its own try/catch (upload failure surfaces an error toast but the claim stands).
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `feat(makeover): expense receipt attachment + approver`.

## Task 5: Status filters on every request list

**Files:** Create `src/components/ui/FilterTabs.vue`. Modify `src/views/Leave.vue`, `src/views/Wfh.vue`, `src/views/Expenses.vue`, `src/views/Attendance.vue`. Test: `src/components/ui/__tests__/FilterTabs.test.js`, `e2e/filters.spec.js`.

**Interfaces:** Produces: `FilterTabs` props `{ options:[{label,value}], modelValue }`, emits `update:modelValue`, renders a button per option with `data-testid="filter-<value>"` and an active style on the selected one. Each list computes a `filtered` array by status and renders `FilterTabs`; selecting narrows the rendered rows; "All" shows all; empty → EmptyState.

- [ ] **Step 1: Failing tests.** `FilterTabs.test.js`: renders a button per option; clicking emits the value; the active option has the active class. `e2e/filters.spec.js`: on `/leaves` with mixed-status leaves, clicking the "Approved" filter shows only approved rows and hides the others; "All" restores; a filter with no matches shows the empty state.
- [ ] **Step 2: Run** `npx vitest run src/components/ui/__tests__/FilterTabs.test.js` then `npx playwright test filters` — Expected: FAIL.
- [ ] **Step 3: Implement** `FilterTabs.vue` and wire each list (status options: All/Pending/Approved/Rejected/Cancelled; Attendance requests use the same; derive status from `status || approval_status`, and docstatus-0 → "Pending"/"Draft" consistent with existing tone maps).
- [ ] **Step 4: Run** both — Expected: PASS.
- [ ] **Step 5: Run full suites** `npx vitest run && npx playwright test` — Expected: all PASS.
- [ ] **Step 6: Commit** `feat(makeover): status filters on leave/wfh/expense/attendance lists`.

## Task 6: Deploy to dev + real-backend validation

**Files:** none (build + deploy + manual verification on `dev-frappe-1`).

- [ ] **Step 1:** Build (`npm run build`), package (`COPYFILE_DISABLE=1 tar --exclude='._*'`), scp → `docker cp` into `dev-frappe-1` → extract into `/home/frappe/frappe-bench/apps/hrms/hrms` → chown frappe → `bench clear-cache`.
- [ ] **Step 2:** As an employee: open the Leave request form — confirm the full field set renders and the leave approver name shows; submit a leave.
- [ ] **Step 3:** Open the WFH form — confirm team-lead + manager names show; submit a WFH request.
- [ ] **Step 4:** Open the Expense form — attach a small test image, submit, confirm the claim is created with the attachment (check via the detail/attachments).
- [ ] **Step 5:** On each list (Leave/WFH/Expenses/Attendance) exercise the status filters against real data.
- [ ] **Step 6:** Fix any real-backend failure at root cause with a covering test; rebuild; re-verify. Summarize results for the user.
