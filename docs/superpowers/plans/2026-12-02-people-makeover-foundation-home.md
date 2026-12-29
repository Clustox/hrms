# People Makeover — Plan 1: Foundation + Home + Approvals

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stand up the new Ionic-free `Clustox People` Vue app shell and ship the Home dashboard with real data plus an approvals inbox (inline + bulk approve), previewable on dev at `/hrms-next`.

**Architecture:** A fresh Vite + Vue 3 app in `frontend-next/` (parallel to the live `frontend/`), plain `vue-router` (no Ionic nav stack → overlays and page data are route-scoped by construction), Pinia for session/UI state, frappe-ui kept only as the data/call layer, Tailwind driven by the design tokens. Built to `hrms/public/frontend_next` and served at `/hrms-next` during dev so the current app keeps running until a single cutover.

**Tech Stack:** Vue 3 (`<script setup>`), Vite 5, vue-router 4, Pinia 2, frappe-ui (data layer only), Tailwind 3, Vitest + @vue/test-utils, Playwright. Node 20.

**Spec:** `docs/superpowers/specs/2026-12-02-people-pwa-makeover-design.md` (read it alongside this plan).

## Global Constraints

- **No `@ionic/vue`** anywhere in `frontend-next/`. frappe-ui is used for `createResource`/`createListResource` and call helpers only.
- Build base `=/assets/hrms/frontend_next/`, outDir `../hrms/public/frontend_next`, entry copied to `hrms/www/hrms_next.html`; dev preview URL `/hrms-next`. The live `frontend/` and `/hrms` are never touched by this plan.
- Fonts: Inter (body), Space Grotesk (headings/numbers); figures use `font-variant-numeric: tabular-nums`. Min hit target 44px. All motion gated by `prefers-reduced-motion: reduce`.
- Design tokens are the single source of color/spacing (CSS vars on `:root` + dark overrides); no hard-coded hex in components.
- Copy rules (verbatim): page/breadcrumb names are human names, **never "Frappe HR"** (product is "Clustox People"); approval state label is **"Pending"** (not "Submitted"); hours render as **"9h 38m"** (not "9.64"); annual balance reads **"N of 10 days left"**; pluralise day/days correctly.
- Every new `@frappe.whitelist()` method has **type-annotated** args (HTTP type-check 500s otherwise).
- Reuse existing backend APIs; the only backend additions allowed are the approvals endpoints in Task 10.

## Review Focus

- **Session lost / API returns HTML (403) where JSON expected** → the data layer shows an error state + toast, never an uncaught promise rejection. → Task 3.
- **Overlay open, then navigation (nav click or browser Back)** → overlay dismisses, no bleed-through of the previous screen. → Task 4.
- **Revisiting a screen** → shows fresh data (revalidated), not a stale cached render. → Task 4.
- **Bulk approve with a partial failure** (one item the user may not decide) → the rest apply, the failures are reported; never all-or-nothing or a silent swallow. → Task 10 / Task 12.
- **Home with no check-in yet / manager with no reports** → Home shows the "Check in" state with no NaN timer; inbox shows the empty state, no error. → Task 7 / Task 10.

---

### Task 1: App scaffold + build/serve wiring

**Files:**
- Create: `frontend-next/package.json`, `frontend-next/vite.config.js`, `frontend-next/index.html`, `frontend-next/src/main.js`, `frontend-next/src/App.vue`, `frontend-next/tailwind.config.js`, `frontend-next/postcss.config.js`, `frontend-next/vitest.config.js`
- Create: `hrms/www/hrms_next.html` + `hrms/www/hrms_next.py` (mirror `hrms/www/hrms.html` + its controller for the `/hrms-next` entry)
- Test: `frontend-next/src/__tests__/smoke.test.js`

**Interfaces:**
- Produces: a buildable app whose `yarn build` emits to `hrms/public/frontend_next` and copies the entry to `hrms/www/hrms_next.html`; `App.vue` renders the text `Clustox People`.

- [ ] **Step 1: Write the failing test** — `smoke.test.js`: mount `App.vue`, assert `wrapper.text()` contains `"Clustox People"`.
- [ ] **Step 2: Run** `cd frontend-next && yarn vitest run` → FAIL (App.vue missing).
- [ ] **Step 3:** Scaffold the app; `vite.config.js` sets `base`/`build.outDir` per Global Constraints and a `copy-html-entry` step to `hrms/www/hrms_next.html`; `App.vue` renders a placeholder with the text.
- [ ] **Step 4: Run** `yarn vitest run` → PASS; and `yarn build` → emits `hrms/public/frontend_next/index.html`.
- [ ] **Step 5: Commit** `feat(next): scaffold Ionic-free People app + dev /hrms-next entry`.

### Task 2: Design tokens + theme store

**Files:**
- Create: `frontend-next/src/styles/tokens.css` (CSS vars, light + dark per spec §5), `frontend-next/src/stores/theme.js`
- Modify: `frontend-next/tailwind.config.js` (map tokens to Tailwind theme)
- Test: `frontend-next/src/stores/__tests__/theme.test.js`

**Interfaces:**
- Produces: `useThemeStore()` with `theme: 'light'|'dark'`, `toggle()`, `init()`; persists to `localStorage['people-theme']` inside try/catch; falls back to `prefers-color-scheme`.

- [ ] **Step 1: Write the failing test** — `toggle()` flips light↔dark and writes localStorage; `init()` with a throwing localStorage does not throw and uses the media-query default.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3:** Implement the store + tokens; apply `data-theme` on `<html>`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): design tokens + light/dark theme store`.

### Task 3: Data layer (central error handling) + session store

**Files:**
- Create: `frontend-next/src/data/useResource.js`, `frontend-next/src/data/call.js`, `frontend-next/src/stores/session.js`
- Test: `frontend-next/src/data/__tests__/useResource.test.js`, `frontend-next/src/stores/__tests__/session.test.js`

**Interfaces:**
- Produces: `useResource({url, params, auto, transform})` → `{ data, loading, error, reload(), fetch(args) }` that on a non-JSON or 4xx/5xx response sets `error` and emits a toast event, **never throws an unhandled rejection**; `useSessionStore()` with `boot()` resolving `{ user, employee, isManager }`, and `employee===null` → route to `invalid-employee` without error.

- [ ] **Step 1: Write the failing tests** — a resource whose fetch resolves to an HTML string (`"<!DOCTYPE…"`) yields `error` set + `data===null` and emits one toast, no throw; `boot()` with no Employee sets `employee=null` and `isManager=false`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3:** Implement over frappe-ui `createResource`, centralizing error normalization (detect non-JSON, surface `error.message`) and a `toastBus` emit.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): resource wrapper with central error handling + session store`.

### Task 4: Router + App shell + overlay-lifecycle + Playwright harness

**Files:**
- Create: `frontend-next/src/router/index.js`, `frontend-next/src/components/shell/{AppShell,Sidebar,NavItem,TopBar,Breadcrumb,UserCard}.vue`, `frontend-next/src/stores/ui.js` (open-overlay registry)
- Create: `frontend-next/playwright.config.js`, `frontend-next/e2e/global-setup.js` (login to dev backend → saved storage state), `frontend-next/e2e/navigation.spec.js`
- Test: the Playwright specs above

**Interfaces:**
- Consumes: `useSessionStore` (Task 3).
- Produces: a router with routes `/home`, `/approvals`, `/invalid-employee`, `/login`; `AppShell` with the 248px sidebar (Me/Team groups, badge counts from a store, ⌘K button, `UserCard`) + top bar (breadcrumb, on-the-clock chip slot, theme + notifications); `useUiStore().closeAllOverlays()` is called from a single `router.afterEach`.

- [ ] **Step 1: Write the failing E2E tests** — `navigation.spec.js`: (a) with an overlay forced open via `ui` store, clicking a nav item navigates **and** the overlay is gone (QA #1 regression); (b) a route component increments a mount counter each visit, proving remount-on-return, i.e. fresh data (QA #2 regression); breadcrumb never shows the text `Frappe HR`.
- [ ] **Step 2: Run** `yarn playwright test` → FAIL (routes/shell missing).
- [ ] **Step 3:** Build the shell + router; `global-setup.js` logs in via `/api/method/login` against the dev backend and saves storage state; `router.afterEach(() => uiStore.closeAllOverlays())`.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): router + app shell + overlay-dismiss-on-nav + e2e harness`.

### Task 5: Overlay primitives — Dialog, SideSheet, Toast

**Files:**
- Create: `frontend-next/src/components/overlay/{Dialog,SideSheet,Toast,ToastHost}.vue`, `frontend-next/src/composables/useOverlay.js`, `frontend-next/src/composables/useFocusTrap.js`
- Test: `frontend-next/src/components/overlay/__tests__/overlay.test.js`

**Interfaces:**
- Consumes: `useUiStore` (Task 4), `toastBus` (Task 3).
- Produces: `useOverlay()` → `open(component, props)`, `close()`; `Dialog`/`SideSheet` use `Teleport` + `useFocusTrap` (focus stays inside **but a native `<input type=date>`/`<select>` inside can still open its picker** — the explicit fix for QA #3), close on Esc + scrim; `ToastHost` renders `Toast` with optional `undo` action, auto-hide 4.5s.

- [ ] **Step 1: Write the failing tests** — Dialog: focus moves inside on open, Esc calls `close`; a focusable `<input type=date>` inside is reachable and `document.activeElement` can land on it (no trap steal); Toast auto-hides after 4.5s and fires `undo`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3:** Implement; focus-trap allows the active element to be the date input (don't re-steal focus on `focusin` when target is inside).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): dialog/side-sheet/toast overlay system with modal-safe inputs`.

### Task 6: Home display components

**Files:**
- Create: `frontend-next/src/components/ui/{Button,IconButton,Card,StatCard,Pill,ProgressBar,WeekBars,EmptyState,Skeleton,Avatar,QuickActionTile}.vue`
- Test: `frontend-next/src/components/ui/__tests__/ui.test.js`

**Interfaces:**
- Produces: presentational components with the props Home needs — `StatCard{label,value,unit,tag,tagTone,pct,bar,foot,href}`, `WeekBars{days:[{day,val,heightPct,tone,hatched,ring}]}`, `Pill{label,tone}`, `ProgressBar{pct,tone}`, `Skeleton{...}`, `QuickActionTile{title,sub,shortcut,icon,href}`.

- [ ] **Step 1: Write the failing tests** — `StatCard` renders value+unit+tag and links to `href`; `WeekBars` renders 5 bars and applies the `hatched` style to a no-record day; `ProgressBar` clamps pct to 0–100.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3:** Implement with tokens + reduced-motion-gated animation classes.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): home display components`.

### Task 7: Home logic composables

**Files:**
- Create: `frontend-next/src/composables/{useShiftClock,useWeekStrip}.js`, `frontend-next/src/utils/{time,workingDays}.js`
- Test: `frontend-next/src/utils/__tests__/{time,workingDays}.test.js`, `frontend-next/src/composables/__tests__/useShiftClock.test.js`

**Interfaces:**
- Produces: `fmtDuration(sec, withSeconds)` → `"9h 38m"` / `"9:38:12"`; `shiftProgress(elapsedSec, targetSec)` → `{pct, remainingLabel}`; `workingDaysBetween(from, to, holidays[])` excludes weekends + holiday dates; `useShiftClock(checkin)` → live `elapsed`, `clock`, `shortTime`, handling **no check-in** (elapsed 0, state `checkedOut`, no NaN).

- [ ] **Step 1: Write the failing tests** — `fmtDuration(34692,false)==="9h 38m"`; `fmtDuration(34692,true)==="9:38:12"`; `workingDaysBetween('2026-12-04','2026-12-08',['2026-12-08'])===2` (Fri+Mon, Mon is holiday → excl; Sat/Sun excl); `useShiftClock(null).clock` is `"0:00:00"` not `NaN` (Review Focus).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): home logic — duration/working-days/shift clock`.

### Task 8: Home dashboard screen

**Files:**
- Create: `frontend-next/src/views/Home.vue`, `frontend-next/src/data/home.js` (resources: attendance timesheet, leave balance map, holidays)
- Test: `frontend-next/e2e/home.spec.js`

**Interfaces:**
- Consumes: Tasks 3, 6, 7; existing APIs `hrms.api.get_attendance_timesheet`, `hrms.api.get_leave_balance_map`, holiday list.
- Produces: the Home route assembling greeting + on-the-clock chip + shift card (clock, progress, `WeekBars`, missed-punch banner) + stat cards (Annual "N of 10 days left", Sick, Attendance %, My requests "Pending") + quick-actions grid with single-letter shortcuts + next-holiday strip.

- [ ] **Step 1: Write the failing E2E** — Home loads for the QA employee; shows a greeting; an Annual stat card whose text matches `/of 10 days left/`; a stat card showing `Pending` (not `Submitted`); pressing `L` navigates to the leave route; no `Frappe HR` text.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3:** Build `Home.vue` wired to real resources; keyboard shortcuts via a `keydown` handler.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): home dashboard`.

### Task 9: Check-in / check-out on Home

**Files:**
- Create: `frontend-next/src/composables/useCheckin.js`
- Modify: `frontend-next/src/views/Home.vue`
- Test: `frontend-next/e2e/checkin.spec.js`

**Interfaces:**
- Consumes: existing check-in endpoints used by the current `useCheckin`; `useOverlay`/toast.
- Produces: `useCheckin()` → `{ isCheckedIn, lastLog, nextAction, toggle() }` where a stale IN (>24h) counts as checked-out; `toggle()` posts the punch optimistically and shows a toast with Undo.

- [ ] **Step 1: Write the failing E2E** — from checked-out state, clicking Check in flips the card to the on-the-clock state and shows a toast; a seeded >24h-old IN renders as "Check in", not "Check out" (reuse the known 24h-stale rule).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3:** Implement against the real endpoints.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): home check-in/out with undo`.

### Task 10: Backend — unified approvals + bulk decision

**Files:**
- Modify: `hrms/api/__init__.py` (add the two methods)
- Test: `hrms/tests/test_approvals_inbox.py`

**Interfaces:**
- Produces: `get_pending_approvals() -> list[dict]` — the caller's **direct reports'** pending items across Leave Application / Attendance Request (WFH + punch) / Expense (each row `{id, doctype, type, employee_name, title, detail, date}`); `bulk_decision(items: str, decision: str) -> dict` where `items` is JSON `[{doctype,name}]`, `decision` in `{"approve","reject"}`, applying each independently with per-item commit/rollback, returning `{"done":[...], "failed":[{name,error}]}` (extends the `bulk_wfh_decision` pattern). Both type-annotated.

- [ ] **Step 1: Write the failing tests** (bench `unittest`) — a manager with 2 reports having 1 pending leave + 1 pending WFH gets 2 rows; a non-manager gets `[]` (Review Focus); `bulk_decision` with one valid + one unauthorized name returns `done:[valid]`, `failed:[unauthorized]`, and the valid one is now Approved.
- [ ] **Step 2: Run** the tests → FAIL.
- [ ] **Step 3:** Implement, reusing existing per-type decision helpers (`set_wfh_decision`, leave approve, expense approve) under the hood.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(api): unified pending approvals + bulk decision`.

### Task 11: Home "Needs your review" inbox — inline approve/decline

**Files:**
- Create: `frontend-next/src/components/approvals/{ApprovalInboxCard,ApprovalRow}.vue`, `frontend-next/src/data/approvals.js`
- Modify: `frontend-next/src/views/Home.vue`, `frontend-next/src/stores/ui.js` (pending badge count)
- Test: `frontend-next/e2e/home-approvals.spec.js`

**Interfaces:**
- Consumes: Task 10 endpoints; `useOverlay`/toast; `useSessionStore.isManager`.
- Produces: the inbox card (managers only) listing rows with inline approve/decline; on action the row animates out, the card counter + the sidebar "Approvals" badge decrement, a toast with Undo appears; empty → "You're all caught up."

- [ ] **Step 1: Write the failing E2E** — as a manager with ≥1 pending item, approving a row removes it, decrements the header count and the sidebar badge, and shows an Undo toast; undo restores the row; a non-manager sees no inbox card.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3:** Implement; optimistic removal with rollback on undo or failure.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): home approvals inbox with inline approve/decline`.

### Task 12: Approvals inbox screen + bulk approve

**Files:**
- Create: `frontend-next/src/views/Approvals.vue`
- Modify: `frontend-next/src/router/index.js` (already has `/approvals`)
- Test: `frontend-next/e2e/approvals.spec.js`

**Interfaces:**
- Consumes: Task 10 endpoints; Tasks 5/6/11 components.
- Produces: the full `/approvals` screen — unified queue with a type filter, multi-select checkboxes + select-all, and a sticky bulk Approve/Reject bar calling `bulk_decision`; partial failures toast "Approved N · M couldn't be processed".

- [ ] **Step 1: Write the failing E2E** — selecting two rows and clicking Approve resolves both and empties them from the list; when one item is non-decidable, the toast reports the partial result and the failed row stays (Review Focus).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3:** Implement selection state + bulk call + result handling.
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** `feat(next): approvals inbox screen with bulk approve/reject`.

---

## Done when
All 12 tasks' tests pass; `/hrms-next` on dev shows the new shell + Home + Approvals wired to real data; the live `/hrms` app is unchanged. Next plans: Attendance, Leave (side-sheet), WFH, Expenses, Salary, People Hub, System screens — each reusing this foundation, then the single prod cutover.
