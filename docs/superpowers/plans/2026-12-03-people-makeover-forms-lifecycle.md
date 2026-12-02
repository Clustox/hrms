# People Makeover — Data-Driven Forms, Request Lifecycle & Profile Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the `/hrms_next` makeover field-accurate forms, a full request lifecycle (view / edit / cancel / withdraw for the owner, open-to-decide for the manager), a real IN/OUT fix-a-punch flow, and a complete employee Profile — all matching the existing `/hrms` app's behaviour.

**Architecture:** Adopt the old app's **data-driven** approach. Forms and detail views render from `hrms.api.get_doctype_fields` (the real doctype meta) through generic `DocForm` / `DocField` / `DocDetail` components, so fields always match the doctype. A single `/requests/:doctype/:name` route serves every request type for view/edit/cancel/decide. Lifecycle uses the same whitelisted endpoints the old app uses (`frappe.client.get` / `set_value` / `submit` / `cancel`, draft-withdraw = `status="Cancelled"` + save). Profile renders the Employee doc plus its `education` and `external_work_history` child tables and personal/bank sections.

**Tech Stack:** Vue 3 `<script setup>`, vue-router 4, Pinia, Tailwind + CSS-var tokens, Vitest + @vue/test-utils (unit), Playwright + `e2e/_mock.js` (route-mocked E2E). Data layer = `src/data/call.js` over `fetch`. No `@ionic/vue`, no frappe-ui.

**Spec:** `docs/superpowers/specs/2026-12-02-people-pwa-makeover-design.md` (overarching makeover design); this plan implements the forms/lifecycle/profile gaps found in dev testing on 2026-12-03.

## Global Constraints

- App base path in prod is `/hrms_next`; router base = `import.meta.env.DEV ? "/" : "/hrms_next"`. Do not hardcode `/hrms_next` in links — use router names/paths.
- All data access goes through `src/data/call.js`'s `call(method, args)`; never `fetch` directly in a component.
- Nothing merges to `develop`. Build on `feat/people-makeover`; deploy only to `dev-frappe-1` (`frappe-dev.theclustox.com`). Prod is untouched.
- `get_doctype_fields` returns only these fieldtypes: Link, Select, Small Text, Text, Long Text, Text Editor, Table, Check, Data, Float, Int, Section Break, Date, Time, Datetime, Currency. Handle exactly this set.
- A submittable request's lifecycle rule (from old `FormView`): employee viewing their OWN pending doc must NOT get a Submit button (submit = approver's approve, backend rejects submit while status Pending) — `canSubmit=false` for that case. Draft-withdraw (docstatus 0) sets `status="Cancelled"` and saves; no docstatus change. Cancelling an APPROVED doc (docstatus 1) is `frappe.client.cancel` and is HR/permission-gated.
- Fix-a-punch Attendance Request must set `custom_is_punch_request=1`, `reason="Missed Punch"`, `company`, `to_date=from_date`, and require `custom_log_type` (IN/OUT) + `custom_punch_time` + `explanation`.
- Commit attribution line: `Co-Authored-By: Claude Opus 4.8 <noreply@anthropic.com>`.

## Review Focus

- **Field value coercion on save:** a Check field must serialize as `0/1`, a Date/Datetime/Time as the Frappe string format, an empty optional Link as `null` not `""` — a wrong shape makes `set_value`/insert silently no-op or 417. → Task 2 tests each fieldtype's round-trip value.
- **Editing a doc you don't own / already-submitted:** DocDetail must render read-only (no Save) when the viewer lacks write perm or `docstatus≠0`, so an employee can't get a dead Save on an approved leave and a manager can't accidentally edit. → Task 4 tests read-only gating.
- **Manager deciding from detail:** Approve on a leave must set status Approved AND submit (ledger entry); Reject sets status only. A punch Approve must submit so the Employee Checkin is created. → Task 4 tests both decisions call the right endpoints.
- **Unknown/again-visited doctype in the route:** `/requests/:doctype/:name` with a doctype the app doesn't configure must show a safe "not available" state, not crash the shell. → Task 3 tests the unconfigured-doctype guard.
- **Profile child table empty / missing:** an employee with no `education` or `external_work_history` rows must render an empty section, not throw on `.map` of undefined. → Task 5 tests empty child tables.

---

## File Structure

- `src/data/doc.js` — doc lifecycle: `getDoc`, `saveDoc`, `submitDoc`, `cancelDoc`, `withdrawDraft`, `getDocPermissions`.
- `src/composables/useDoctypeFields.js` — fetch + in-memory cache of `get_doctype_fields`; `fieldConfig(doctype)` applies per-doctype create-form shaping (visible fields, relabels, reqd, order, defaults).
- `src/components/doc/DocField.vue` — render ONE field by fieldtype (label + control), `v-model`.
- `src/components/doc/DocForm.vue` — render a field list into a reactive model; emits `submit` with the model; `readOnly` prop.
- `src/components/doc/DocDetail.vue` — load a doc, show status badge, DocForm (read-only or editable), and the right action buttons (Save / Withdraw / Cancel / Approve / Reject) per role + docstatus.
- `src/views/RequestDetail.vue` — route wrapper for `/requests/:doctype/:name`; resolves label, guards unconfigured doctypes, renders DocDetail inside the shell.
- `src/components/attendance/PunchRequestForm.vue` — IN/OUT + time + date + reason punch request (replaces fix-a-punch use of `RequestForm`).
- `src/components/profile/ProfileSections.vue` — personal/bank/contact field sections + child-table sections (education, external_work_history) from the Employee doc.
- Modify: `src/router/index.js` (add `/requests/:doctype/:name`), `src/views/Leave.vue`, `src/views/Expenses.vue`, `src/views/Wfh.vue`, `src/components/attendance/RecentRequests.vue`, `src/components/approvals/ApprovalRow.vue` (make rows link to detail), `src/views/Attendance.vue` (wire Fix-a-punch to PunchRequestForm), `src/views/Profile.vue` (render ProfileSections).

---

## Task 1: Doc lifecycle data layer

**Files:**
- Create: `src/data/doc.js`
- Test: `src/data/__tests__/doc.spec.js`

**Interfaces:**
- Consumes: `call(method, args)` from `src/data/call.js`.
- Produces:
  - `getDoc(doctype, name) -> Promise<doc>` (via `frappe.client.get`)
  - `getDocPermissions(doctype, name) -> Promise<{read,write,submit,cancel,delete,...}>` (via `frappe.client.get_doc_permissions`, returns `.docinfo`/`.permissions` → normalize to a flat booleans object)
  - `saveDoc(doctype, name, changes) -> Promise<void>` (one `frappe.client.set_value` with the `fieldname→value` map)
  - `submitDoc(doc) -> Promise<void>` (`frappe.client.submit`, passes the full doc)
  - `cancelDoc(doctype, name) -> Promise<void>` (`frappe.client.cancel`)
  - `withdrawDraft(doctype, name) -> Promise<void>` (`frappe.client.set_value` setting `status="Cancelled"`)

- [ ] **Step 1: Write failing tests** in `doc.spec.js` with `call` mocked (`vi.mock("@/data/call")`):
  - `getDoc("Leave Application","LV1")` calls `call("frappe.client.get", { doctype:"Leave Application", name:"LV1" })` and returns the resolved doc.
  - `saveDoc("Leave Application","LV1",{from_date:"2026-12-07"})` calls `call("frappe.client.set_value", { doctype:"Leave Application", name:"LV1", fieldname:{from_date:"2026-12-07"} })`.
  - `submitDoc({doctype:"Leave Application",name:"LV1"})` calls `call("frappe.client.submit", { doc:{...} })`.
  - `cancelDoc("Leave Application","LV1")` calls `call("frappe.client.cancel", { doctype:"Leave Application", name:"LV1" })`.
  - `withdrawDraft("Leave Application","LV1")` calls `set_value` with `fieldname:{status:"Cancelled"}`.
- [ ] **Step 2: Run** `npx vitest run src/data/__tests__/doc.spec.js` — Expected: FAIL (module not found).
- [ ] **Step 3: Implement** the six functions in `src/data/doc.js` with the signatures above.
- [ ] **Step 4: Run** the same command — Expected: PASS.
- [ ] **Step 5: Commit** `feat(makeover): doc lifecycle data layer`.

---

## Task 2: DocField + value coercion

**Files:**
- Create: `src/components/doc/DocField.vue`, `src/utils/docValues.js`
- Test: `src/utils/__tests__/docValues.spec.js`, `src/components/doc/__tests__/DocField.spec.js`

**Interfaces:**
- Produces:
  - `coerceOut(field, value) -> any` in `docValues.js` — value as Frappe expects on save: Check→`1|0`; empty Link/Data/Select→`null`; Date/Datetime/Time passthrough string; Float/Int/Currency→Number or `null`.
  - `coerceIn(field, value) -> any` — value for the control: Check→`boolean`; others passthrough.
  - `DocField.vue` props `{ field, modelValue, readOnly }`, emits `update:modelValue`. Renders control per `field.fieldtype`: Check→checkbox; Select→`<select>` from `field.options` split on newline; Date/Time/Datetime→native inputs; Int/Float/Currency→number; Link→text input (typeahead out of scope); Text/Long Text/Small Text/Text Editor→textarea; Data→text. Section Break→a subheading from `field.label`. **Table→read-only** (a compact list of child rows; generic child-table editing is out of scope). Shows `*` when `field.reqd`.

- [ ] **Step 1: Write failing tests**:
  - `docValues.spec.js`: `coerceOut({fieldtype:"Check"}, true) === 1`; `coerceOut({fieldtype:"Check"}, false) === 0`; `coerceOut({fieldtype:"Link"}, "") === null`; `coerceOut({fieldtype:"Float"}, "3.5") === 3.5`; `coerceOut({fieldtype:"Data"}, "x") === "x"`; `coerceIn({fieldtype:"Check"}, 1) === true`.
  - `DocField.spec.js` (mount): a `Select` field with `options:"IN\nOUT"` renders two `<option>`s; a `Check` field renders a checkbox whose `checked` follows `modelValue`; a `reqd` field shows `*`; `readOnly` disables the control.
- [ ] **Step 2: Run** `npx vitest run src/utils/__tests__/docValues.spec.js src/components/doc/__tests__/DocField.spec.js` — Expected: FAIL.
- [ ] **Step 3: Implement** `docValues.js` then `DocField.vue` using the design tokens/control classes already used in `LeaveRequestForm.vue` (`h-11 px-3 rounded-control border border-line-control bg-surface text-sm`).
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `feat(makeover): DocField renderer + value coercion`.

---

## Task 3: DocForm + useDoctypeFields + create-form field config

**Files:**
- Create: `src/components/doc/DocForm.vue`, `src/composables/useDoctypeFields.js`
- Test: `src/composables/__tests__/useDoctypeFields.spec.js`, `src/components/doc/__tests__/DocForm.spec.js`

**Interfaces:**
- Consumes: `getDoctypeFields` via `call("hrms.api.get_doctype_fields",{doctype})`; `DocField` (Task 2); `coerceOut` (Task 2).
- Produces:
  - `useDoctypeFields()` → `{ load(doctype): Promise<field[]>, cache }` (memoized per doctype).
  - `fieldConfig(doctype) -> { create: string[]|null, relabel: Record<string,string>, reqd: string[], defaults: Record<string,any>, order: string[] }` — per-doctype shaping for the CREATE form. Configured entries:
    - `"Attendance Request"` (punch): `create:["from_date","custom_log_type","custom_punch_time","explanation"]`, `relabel:{from_date:"Date",explanation:"Reason"}`, `reqd:["custom_log_type","custom_punch_time","explanation"]`, `order` same as `create`.
    - `"Leave Application"`: `create:null` (show all meta fields not hidden/read_only), `relabel:{}`, `reqd:[]`.
    - **Expense Claim create stays bespoke** (its required `expenses` child table needs the single-row UX the existing `Expenses.vue` already has); DocForm/DocDetail still render Expense Claim for *viewing* (parent fields + read-only expense rows). Expand `Expenses.vue`'s create fields to match the parent doctype where sensible, but do not route Expense create through the generic DocForm.
  - `DocForm.vue` props `{ fields, modelValue, readOnly }`, emits `update:modelValue` and `submit`. Renders a `DocField` per field (skipping `hidden`), two-column grid except for Table/Text/Section Break which span full width; a submit button when not `readOnly`. Builds the save payload with `coerceOut`.

- [ ] **Step 1: Write failing tests**:
  - `useDoctypeFields.spec.js` (`call` mocked): `load("Leave Application")` calls `get_doctype_fields` once; a second `load` of the same doctype does NOT call again (cache). `fieldConfig("Attendance Request").create` equals the four punch fields in order; `fieldConfig("Leave Application").create === null`.
  - `DocForm.spec.js` (mount with 3 stub fields incl. one `reqd`): renders 3 `DocField`s; submitting emits `submit` with a model that has `coerceOut` applied (a Check field comes through as `1`); `readOnly` hides the submit button.
- [ ] **Step 2: Run** the two specs — Expected: FAIL.
- [ ] **Step 3: Implement** `useDoctypeFields.js` then `DocForm.vue`.
- [ ] **Step 4: Run** — Expected: PASS.
- [ ] **Step 5: Commit** `feat(makeover): data-driven DocForm + doctype field config`.

---

## Task 4: DocDetail + RequestDetail route (view / edit / withdraw / cancel / decide)

**Files:**
- Create: `src/components/doc/DocDetail.vue`, `src/views/RequestDetail.vue`
- Modify: `src/router/index.js`
- Test: `src/components/doc/__tests__/DocDetail.spec.js`, `e2e/request-detail.spec.js`

**Interfaces:**
- Consumes: `getDoc`, `getDocPermissions`, `saveDoc`, `submitDoc`, `cancelDoc`, `withdrawDraft` (Task 1); `useDoctypeFields`, `DocForm` (Task 3); `useSessionStore` (`.employee`).
- Produces:
  - `DocDetail.vue` props `{ doctype, name }`. Loads fields + doc + perms. Computes:
    - `statusText = doc.status || doc.approval_status`; status badge via existing `Pill`.
    - `isOwner = doc.employee === session.employee`.
    - `canEdit = perms.write && Number(doc.docstatus)===0 && statusText!=="Cancelled"`.
    - `canWithdraw = isOwner && Number(doc.docstatus)===0 && statusText!=="Cancelled"` (draft-withdraw).
    - `canDecide = !isOwner && perms.submit && Number(doc.docstatus)===0 && (statusText||"Pending")==="Pending"` → Approve/Reject buttons.
    - `canCancelApproved = perms.cancel && Number(doc.docstatus)===1`.
    - Approve: `saveDoc(status:"Approved")` then `submitDoc(doc)`. Reject: `saveDoc(status:"Rejected")`. Withdraw: `withdrawDraft`. Save edits: `saveDoc(changes)`. Cancel approved: `cancelDoc`.
    - Emits `changed` after any successful action (parent refetches / routes back).
  - Route `{ path:"/requests/:doctype/:name", name:"RequestDetail", component: RequestDetail }`. `RequestDetail.vue` reads `route.params`, guards doctypes not in an allowlist `["Leave Application","Attendance Request","Expense Claim"]` with an EmptyState ("This request type isn't available here."), else renders `DocDetail`.

- [ ] **Step 1: Write failing unit tests** `DocDetail.spec.js` (mock `@/data/doc`, `@/composables/useDoctypeFields`, session store):
  - Owner + docstatus 0 + perms.write → Save and Withdraw shown, Approve/Reject NOT shown, no Submit button.
  - Non-owner + perms.submit + status Pending → Approve and Reject shown; clicking Approve calls `saveDoc` with `{status:"Approved"}` then `submitDoc`; clicking Reject calls `saveDoc` with `{status:"Rejected"}` only.
  - docstatus 1 (approved) → form read-only, no Save/Withdraw; Cancel shown only when `perms.cancel`.
- [ ] **Step 2: Run** `npx vitest run src/components/doc/__tests__/DocDetail.spec.js` — Expected: FAIL.
- [ ] **Step 3: Implement** `DocDetail.vue`, `RequestDetail.vue`, add the route.
- [ ] **Step 4: Run** the unit spec — Expected: PASS.
- [ ] **Step 5: Write failing E2E** `e2e/request-detail.spec.js` using `mockApi`: mock `get_doctype_fields` (Leave), `frappe.client.get` (a pending leave owned by the session employee), `get_doc_permissions` (write true, submit false). Navigate to `/requests/Leave Application/LV1`; assert status badge "Pending", a "Withdraw" button visible, no "Approve". Then a second case with a non-owner doc + submit perm asserts "Approve"/"Reject" visible and that clicking Approve posts to `frappe.client.submit`.
- [ ] **Step 6: Run** `npx playwright test request-detail` — Expected: PASS.
- [ ] **Step 7: Commit** `feat(makeover): request detail with view/edit/withdraw/cancel/decide`.

---

## Task 5: Wire lists to detail + rebuild fix-a-punch + full Profile

**Files:**
- Modify: `src/views/Leave.vue`, `src/views/Expenses.vue`, `src/views/Wfh.vue`, `src/components/attendance/RecentRequests.vue`, `src/components/approvals/ApprovalRow.vue`, `src/views/Attendance.vue`
- Create: `src/components/attendance/PunchRequestForm.vue`, `src/components/profile/ProfileSections.vue`
- Modify: `src/views/Profile.vue`
- Test: `src/components/attendance/__tests__/PunchRequestForm.spec.js`, `src/components/profile/__tests__/ProfileSections.spec.js`, `e2e/profile.spec.js`, `e2e/fix-a-punch.spec.js`

**Interfaces:**
- Consumes: `router.push({name:"RequestDetail", params:{doctype, name}})`; `call` for insert; `DocField`/coercion for the punch form; the Employee doc shape.
- Produces:
  - Each request-list row (leave item, expense item, WFH item, recent attendance request, approval row) becomes a link/`@click` → `RequestDetail` for its `{doctype,name}`.
  - `PunchRequestForm.vue`: controls Date, Log type (`<select>` IN/OUT), Time (`type="time"`), Reason (textarea). On submit `call("frappe.client.insert",{doc})` with `doctype:"Attendance Request", employee, company, from_date, to_date:from_date, custom_is_punch_request:1, reason:"Missed Punch", custom_log_type, custom_punch_time, explanation`. Emits `submitted`.
  - `ProfileSections.vue` props `{ employee }` (the Employee doc). Renders: Personal (date_of_birth, gender, blood_group, marital_status, personal_email, mobile, passport_number), Bank (bank_name, bank_ac_no, iban), Emergency (person_to_be_contacted, emergency_phone_number, relation), and two child-table sections — Education (`employee.education` rows: school_univ, qualification, year_of_passing) and Work History (`employee.external_work_history` rows: company_name, designation, total_experience). Any missing field/row renders nothing (no throw); a section with no data shows a muted "Not provided".
- Modify `Attendance.vue` Fix-a-punch side-sheet to use `PunchRequestForm` instead of `RequestForm`. Modify `Profile.vue` to fetch the full Employee doc (`frappe.client.get` "Employee", `session.employee`) and render `ProfileSections`.

- [ ] **Step 1: Write failing unit tests**:
  - `PunchRequestForm.spec.js` (mount, `call` mocked): filling Date/Log type OUT/Time/Reason and submitting calls `frappe.client.insert` with `custom_is_punch_request:1`, `custom_log_type:"OUT"`, `reason:"Missed Punch"`, `to_date === from_date`.
  - `ProfileSections.spec.js`: an employee with one `education` row renders its qualification; an employee with `education: []`/undefined renders the Education section with "Not provided" and does not throw.
- [ ] **Step 2: Run** `npx vitest run src/components/attendance/__tests__/PunchRequestForm.spec.js src/components/profile/__tests__/ProfileSections.spec.js` — Expected: FAIL.
- [ ] **Step 3: Implement** `PunchRequestForm.vue` and `ProfileSections.vue`; wire `Attendance.vue` and `Profile.vue`; make the five list rows navigate to `RequestDetail`.
- [ ] **Step 4: Run** the two unit specs — Expected: PASS.
- [ ] **Step 5: Write failing E2E** `e2e/fix-a-punch.spec.js` (open Attendance, open Fix-a-punch, assert Log type select with IN/OUT + a time input exist, submit, assert insert payload surfaced success) and `e2e/profile.spec.js` (mock Employee doc with education + work history, assert both sections render their rows).
- [ ] **Step 6: Run** `npx playwright test fix-a-punch profile` — Expected: PASS.
- [ ] **Step 7: Run full suites** `npx vitest run && npx playwright test` — Expected: all PASS.
- [ ] **Step 8: Commit** `feat(makeover): request detail links, IN/OUT fix-a-punch, full profile`.

---

## Task 6: Deploy to dev + real-backend validation

**Files:** none (build + deploy + manual verification against `dev-frappe-1`).

**Interfaces:** Consumes the whole branch. This task exists because route-mocked E2E cannot catch real doctype/endpoint shape mismatches — the class of bug that bit leave-approver, geolocation and expense on previous passes.

- [ ] **Step 1:** `npm run build` in `frontend-next/`; package with `COPYFILE_DISABLE=1 tar --exclude='._*'`; scp → `docker cp` into `dev-frappe-1`; extract into the hrms app dir; chown frappe; `bench clear-cache`. (Same process as prior makeover deploys — dev only.)
- [ ] **Step 2:** As employee (`sarah.phillips.ct00270@example.com`): apply a leave → open it from the list (detail renders real fields) → edit its date while pending → withdraw it. Confirm each succeeds against the real backend; capture any error message.
- [ ] **Step 3:** Fix-a-punch: submit an IN and an OUT punch request; confirm the Attendance Request is created with the punch fields.
- [ ] **Step 4:** As manager (`david.garcia.ct00046@example.com`): open a direct report's pending leave from Approvals → read details → Approve (confirm it submits + ledger) and Reject another.
- [ ] **Step 5:** Open Profile; confirm education, work history, personal and bank sections populate from the real Employee doc.
- [ ] **Step 6:** For any real-backend failure, apply systematic-debugging, fix at root cause with a covering test, rebuild, re-verify. Record outcomes.
- [ ] **Step 7: Commit** any fixes; summarize validation results for the user.
