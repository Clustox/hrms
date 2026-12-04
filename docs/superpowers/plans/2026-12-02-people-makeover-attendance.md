# People Makeover — Plan 2: Attendance

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Attendance area of the new app — a month calendar, a KPI strip, a selected-day timeline, a timesheet table with CSV export, recent requests, a "fix a punch / request attendance" side-sheet, and a Mine/Team toggle — replacing the `/attendance` placeholder.

**Architecture:** Reuses the Plan 1 foundation (shell, `useResource`, overlay system, tokens, UI components). All day/KPI/CSV/timeline math lives in pure, unit-tested utils; the screen + interactions are verified with route-mocked Playwright E2E (same pattern as Plan 1). Builds the `SideSheet` deferred from Plan 1 (its first consumer is the request form).

**Tech Stack:** Vue 3 (`<script setup>`), vue-router, Pinia, Tailwind + tokens, Vitest + @vue/test-utils, Playwright. All in `frontend-next/`.

**Spec:** `docs/superpowers/specs/2026-12-02-people-pwa-makeover-design.md` (§6 Attendance) + `~/Downloads/clustox-people-redesign/HANDOFF.md` (Attendance behaviour).

## Global Constraints

- All new code in `frontend-next/`; **no `@ionic/vue`**; reuse Plan 1's `useResource`/`call`, overlay (`Dialog`/`SideSheet`/`Toast`), tokens, and `src/components/ui/*`.
- Dates compared by **local calendar day** (`YYYY-MM-DD`), never via `toISOString()` slicing of a local Date (off-by-one). Frappe datetimes parsed with `parseFrappeDateTime` (Safari-safe), never `new Date("YYYY-MM-DD HH:MM:SS")`.
- Hours render as **"9h 38m"**; status copy is human (**"Pending"**, never "Submitted"/"Frappe HR"). Weeks are **Monday-start**; weekend = Sat/Sun.
- Existing APIs consumed: `hrms.api.get_attendance_timesheet(from_date,to_date)` → rows `{attendance_date, in_time, out_time, working_hours, status, late_entry, early_exit, in_location, out_location}`; `hrms.api.get_holidays_for_employee(employee)`; team view `hrms.api.get_timesheet_overview(scope)` + `hrms.api.get_team_member_attendance_timesheet(employee,from,to)`. Attendance/punch requests created via `frappe.client.insert` ("Attendance Request"). No backend changes in this plan.
- Reduced-motion honored; 44px hit targets.

## Review Focus

- **Empty / future month** (no rows) → calendar + KPIs render, counts are 0 not `NaN`, no crash. → Task 2.
- **Day with IN but no OUT** (missing punch) → calendar cell + day timeline show "in progress / missing", never "Absent". → Task 1 / Task 5.
- **Timezone off-by-one** — a calendar cell's date must equal the row's `attendance_date` string exactly. → Task 1.
- **CSV with empty/°special values** (null out_time, comma in status) → valid, escaped CSV; no broken rows. → Task 2.
- **Team view for a non-manager / fetch failure, and drilling into a non-report** → empty state + no error cascade; server blocks a non-report drilldown. → Task 8.

---

### Task 1: Calendar + day-status logic

**Files:**
- Create: `frontend-next/src/utils/calendar.js`
- Test: `frontend-next/src/utils/__tests__/calendar.test.js`

**Interfaces:**
- Produces: `buildMonthGrid(year, month0, { todayISO, holidays = [], rowsByDate = {} }) → week[][]` where each cell is `{ date|null, dayNum, inMonth, isToday, isWeekend, isHoliday, status, hours }`, Monday-first, padded to whole weeks. `status ∈ "present"|"absent"|"leave"|"wfh"|"missing"|"holiday"|"none"` derived from the row's `status` (Present→present, Absent→absent, "On Leave"→leave, "Work From Home"→wfh, "Checked In"/"Missing Punch"→missing), with a holiday date overriding to "holiday" and a past in-month weekday with no row → "none".

- [ ] **Step 1: Write the failing test** — `buildMonthGrid(2026, 11, {todayISO:"2026-12-02", holidays:["2026-12-25"], rowsByDate:{"2026-12-01":{status:"Present",working_hours:9}}})`: the cell for `2026-12-01` has `status:"present"`, `date:"2026-12-01"` (no off-by-one), the `2026-12-25` cell `isHoliday:true` `status:"holiday"`, the `2026-12-02` cell `isToday:true`, a Saturday cell `isWeekend:true`, and every week has length 7.
- [ ] **Step 2: Run** `cd frontend-next && npx vitest run src/utils/__tests__/calendar.test.js` → FAIL.
- [ ] **Step 3: Implement** `buildMonthGrid` building dates from local components (no UTC slicing).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): month-calendar grid + day-status logic`.

### Task 2: KPI, CSV, and timeline logic

**Files:**
- Create: `frontend-next/src/utils/attendance.js`
- Test: `frontend-next/src/utils/__tests__/attendance.test.js`

**Interfaces:**
- Produces: `attendanceSummary(rows, workingDays) → { present, absent, leave, avgHours, pct }` (present counts Present/Checked In/Missing Punch/Half Day/WFH; `pct` 0 when `workingDays` 0, never `NaN`); `timesheetCsv(rows) → string` (BOM + `\r\n`, columns Date / Check-in / Check-out / Hours("9h 38m") / Status, each cell escaped for `[",\n\r]`); `dayTimeline(row) → { hasIn, hasOut, inPct, outPct }` positioning `in_time`/`out_time` on an 8:00→24:00 (16h) bar as 0–100%, clamped.

- [ ] **Step 1: Write the failing tests** — `attendanceSummary([],0).pct === 0` (not NaN); a Present 9h + an Absent day → `{present:1,absent:1}` and `avgHours` from worked days; `timesheetCsv([{attendance_date:"2026-12-01",in_time:"2026-12-01 09:00:00",out_time:null,working_hours:0,status:"Missing Punch"}])` starts with the BOM, has a header row and one data row whose Hours is `0h 00m`; `dayTimeline({in_time:"2026-12-01 08:00:00"}).inPct === 0` and an out at 24:00 → `outPct === 100`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement**, reusing `fmtDuration`/`parseFrappeDateTime` from `utils/time`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): attendance KPI + CSV + day-timeline logic`.

### Task 3: MonthCalendar component

**Files:**
- Create: `frontend-next/src/components/attendance/MonthCalendar.vue`
- Test: `frontend-next/src/components/attendance/__tests__/calendar.test.js`

**Interfaces:**
- Consumes: Task 1 `buildMonthGrid`.
- Produces: `MonthCalendar` props `{ year, month0, todayISO, holidays, rowsByDate, selected }`, emits `select(dateStr)`; renders a 7-col grid with weekday headers; a cell carries `data-testid="day"` + `data-date` + `data-status`; present = dark, today = green "Live" marker, holiday = blue, weekend hatched (tokens only); a `null`/out-of-month cell is non-interactive.

- [ ] **Step 1: Write the failing test** — mount with one present day + a holiday; the present cell has `data-status="present"`, the holiday cell `data-status="holiday"`; clicking a day cell emits `select` with its `data-date`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): month calendar component`.

### Task 4: Attendance screen — month switcher, KPI strip, calendar

**Files:**
- Create: `frontend-next/src/views/Attendance.vue`
- Modify: `frontend-next/src/router/index.js` (point `/attendance` at it; drop the placeholder for this path), `frontend-next/e2e/navigation.spec.js` if it asserts the placeholder
- Test: `frontend-next/e2e/attendance.spec.js`

**Interfaces:**
- Consumes: Tasks 1–3, `get_attendance_timesheet`, `get_holidays_for_employee`, Plan 1 shell/components.
- Produces: the `/attendance` route — a Mine/Team segmented control, a month switcher (prev/next + label), a single bordered **KPI strip** (Present / Absent / Leave / Avg hours), the `MonthCalendar`, and a primary "Fix a punch" button. Refetches the timesheet for the visible month on change. `data-testid="attendance"`, `data-testid="kpi-strip"`, month label `data-testid="month-label"`.

- [ ] **Step 1: Write the failing E2E** (route-mocked, pattern from Plan 1 `e2e/_mock.js`) — mock the timesheet for the current month; `/attendance` shows the KPI strip with a present count, the calendar renders day cells, clicking "next month" changes the `month-label` and refetches; no "Frappe HR".
- [ ] **Step 2: Run** `npx playwright test attendance.spec.js` → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): attendance screen — month switcher + KPI strip + calendar`.

### Task 5: Selected-day panel (timeline + location + request-this-day)

**Files:**
- Create: `frontend-next/src/components/attendance/SelectedDayPanel.vue`
- Modify: `frontend-next/src/views/Attendance.vue` (show panel on day select)
- Test: `frontend-next/src/components/attendance/__tests__/selected-day.test.js`, add to `e2e/attendance.spec.js`

**Interfaces:**
- Consumes: Task 2 `dayTimeline`.
- Produces: `SelectedDayPanel` props `{ date, row }`, emits `request-day`; renders the 8 AM–12 AM timeline bar with an in/out block positioned by `dayTimeline`, the check-in/out times + location labels, and — when `row` is null/absent — a **"Request attendance for this day"** button (`data-testid="request-day-btn"`) that emits `request-day`. A missing-punch day (in, no out) shows the open block, never "Absent".

- [ ] **Step 1: Write the failing component test** — with a full day the timeline shows both blocks; with `row=null` the panel shows the request button and emits `request-day` on click; with in-only the panel shows the in time and no "Absent".
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): selected-day timeline panel`.

### Task 6: Timesheet table + CSV export

**Files:**
- Create: `frontend-next/src/components/attendance/TimesheetTable.vue`
- Modify: `frontend-next/src/views/Attendance.vue` (render below the calendar)
- Test: add to `e2e/attendance.spec.js`

**Interfaces:**
- Consumes: Task 2 `timesheetCsv`, `fmtDuration`.
- Produces: `TimesheetTable` props `{ rows }` — columns Date / Check-in / Check-out / Worked ("9h 38m" + a mini bar) / Status (a `Pill`); horizontal scroll on narrow; an **Export CSV** button (`data-testid="export-csv"`) that downloads `attendance-<month>.csv` from `timesheetCsv` via a Blob.

- [ ] **Step 1: Write the failing E2E** — the table shows a row with "9h 38m" and a status pill; clicking Export CSV triggers a download whose filename matches `attendance-\d{4}-\d{2}\.csv` (assert via Playwright `page.waitForEvent("download")`).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): timesheet table + CSV export`.

### Task 7: Recent requests list

**Files:**
- Create: `frontend-next/src/components/attendance/RecentRequests.vue`, `frontend-next/src/data/attendanceRequests.js`
- Modify: `frontend-next/src/views/Attendance.vue`
- Test: add to `e2e/attendance.spec.js`

**Interfaces:**
- Consumes: a list resource over "Attendance Request" (via `call("frappe.client.get_list", …)` filtered to the employee, recent first) exposing `{ rows }`.
- Produces: `RecentRequests` rendering each request with a status `Pill` — **Pending** (info), **Draft** (warn) + a "Finish" link, **Approved** (success), **Rejected** (neutral); empty state when none. `data-testid="recent-requests"`.

- [ ] **Step 1: Write the failing E2E** — mock the list with a Pending and a Draft request; the Pending renders an info pill reading "Pending", the Draft a warn pill with a "Finish" link; an empty list shows the empty state.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): recent attendance requests list`.

### Task 8: Fix-a-punch / request-attendance side-sheet (builds `SideSheet`)

**Files:**
- Create: `frontend-next/src/components/overlay/SideSheet.vue`, `frontend-next/src/components/attendance/RequestForm.vue`
- Modify: `frontend-next/src/views/Attendance.vue` (open the sheet from "Fix a punch" and from `request-day`)
- Test: `frontend-next/src/components/overlay/__tests__/sidesheet.test.js`, add to `e2e/attendance.spec.js`

**Interfaces:**
- Consumes: Plan 1 `useFocusTrap`/`useOverlay`/`toastBus`; `call("frappe.client.insert", { doc: { doctype:"Attendance Request", … } })`.
- Produces: `SideSheet` (right-anchored sibling of `Dialog`: Teleport, scrim, focus-trap that leaves inner inputs usable, Esc + route dismiss) and `RequestForm` — fields date(s), reason (Work From Home / On Duty / **Missed Punch**), explanation; Submit inserts the Attendance Request, toasts success, closes, and refreshes `RecentRequests`. Prefills the date when opened from a selected day.

- [ ] **Step 1: Write the failing tests** — SideSheet component: opens on `open`, Esc emits close, a native date input inside keeps focus (focus-trap safe). E2E: clicking "Fix a punch" opens the sheet; filling it and Submit calls `frappe.client.insert` with doctype "Attendance Request" and shows a success toast; the sheet closes.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** (reuse `Dialog`'s trap/dismiss mechanics for `SideSheet`).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): side-sheet + attendance/punch request form`.

### Task 9: Mine / Team view

**Files:**
- Create: `frontend-next/src/components/attendance/TeamAttendance.vue`
- Modify: `frontend-next/src/views/Attendance.vue` (Team segment)
- Test: add to `e2e/attendance.spec.js`

**Interfaces:**
- Consumes: `get_timesheet_overview(scope="subordinates")` (per-report present/late/worked/expected) and `get_team_member_attendance_timesheet(employee,from,to)` for drilldown; `session.isManager`.
- Produces: the Team segment — a per-report summary row list; clicking a report drills into their timesheet (reusing `TimesheetTable`); non-managers see an empty/"no team" state; a fetch failure shows an error state, not a cascade. Only shown when `session.isManager`.

- [ ] **Step 1: Write the failing E2E** — as a manager, the Team segment lists reports with their present counts; clicking one shows their timesheet rows; as a non-manager the Team segment shows the no-team state.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): attendance team view`.

---

## Done when
All 9 tasks' tests pass (unit + route-mocked E2E); `/attendance` in the new app shows the calendar, KPI strip, selected-day timeline, timesheet + CSV, recent requests, the fix-a-punch side-sheet, and a Mine/Team toggle — all wired to existing APIs, with the live `/hrms` app untouched. Next plans: Leave (side-sheet request flow), WFH, Expenses, Salary, People Hub, System screens → then the single prod cutover.
