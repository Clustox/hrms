# Clustox People — PWA complete makeover (design spec)

**Status:** Draft for approval · **Date:** 2026-12-02 · **Owner:** Hamad
**Design source:** `~/Downloads/clustox-people-redesign/` (`HANDOFF.md` + `screens/{Main,Attendance,Leave}.dc.html`)

## 1. Intent & why

The `/hrms` self-service app is a fork of frappe/hrms's **mobile-first Ionic PWA**, but Clustox uses it on **desktop/web**. A QA pass (2026-12-02) found the pain is ~4 *systemic* patterns caused by that mismatch, not isolated bugs:

1. Overlays (filter modal) persist across navigation — no route/overlay lifecycle (Ionic overlays + cached nav stack).
2. "Old page doesn't refresh" — Ionic keeps pages alive; only 3/34 views refetch on re-enter.
3. Date pickers don't open inside modals — native `<input type=date>` in the ion-modal focus-trap.
4. Service-worker caching → "changes not reflected"; plus unhandled promise rejections, misconfigured Sentry, a `Select {0}` i18n leak, and a mobile bottom-sheet used as a desktop modal.

The fix is to **rebuild the front end as a purpose-built, desktop-first (responsive) Vue app with no Ionic**, reusing the existing backend. Hamad produced a new desktop design (Home, Attendance, Leave) that this spec adopts as the visual + interaction language.

## 2. Goals / non-goals / anti-goals

**Goals**
- A single **desktop-first, responsive** experience that replaces the current `/hrms` app.
- **Remove the root causes** above by dropping Ionic's nav-stack/overlay model (plain `vue-router` + a proper overlay system).
- Match the new design language (tokens, shell, motion) from the HANDOFF across **every** screen.
- First-class **approvals**: an inbox with inline approve/decline **and bulk approve/reject**.
- The copy fixes from the HANDOFF (`Submitted→Pending`, `9.64→9h 38m`, `1 of 10 days left`, correct pluralisation, better empty states).
- **Real test coverage**: unit (Vitest) + E2E (Playwright) + per-screen visual check; the QA findings become regression tests.
- Light + dark themes.

**Non-goals**
- No backend / API changes beyond additive endpoints the UI needs (e.g. a unified approvals list, a bulk-approve that covers leave+expense, extending the existing `bulk_wfh_decision`). No data-model changes.
- No new HR features beyond what the design + bulk-approve imply.
- The Frappe Desk (admin) UI is untouched.
- Not a native mobile app — responsive web only.

**Anti-goals**
- Not a big-bang partial swap: we will not ship a half-migrated app to prod. Build fully on dev, cut over once.
- Not a thin re-theme of the Ionic app (that would keep the root-cause bugs).

## 3. Decisions already made (by Hamad, 2026-12-02)

| Decision | Choice |
|---|---|
| Approach | **New desktop shell — drop Ionic on desktop** (plain Vue + vue-router + proper dialogs) |
| Scope | **Complete app makeover**, with proper testing |
| Mobile | **Desktop-first, responsive**; retire the separate Ionic mobile views over time |
| Undesigned areas | **I design-to-match as I build**, showing each screen on dev for approval |
| Rollout | **Build fully on dev, then a single clean cutover** to prod |

## 4. Architecture

**Stack**
- **Vue 3** (`<script setup>`) + **Vite** + **vue-router 4** + **Pinia** (app/session/data stores).
- **Tailwind** (already present) driven by the HANDOFF **design tokens** (CSS variables on `:root`, dark overrides).
- **frappe-ui** kept **only** for its data layer (`createResource`/`createListResource`, call wrappers) and a few headless primitives — **`@ionic/vue` removed entirely**.
- **Inter** (body) + **Space Grotesk** (headings/numbers) via Google Fonts; `tabular-nums` for figures.

**App shell** (`AppShell.vue`): 248px sidebar on the page background (logo, ⌘K button, "Me"/"Team" nav groups with badge counts, user card) + content in a 20px-radius white panel inset 12px, with a breadcrumb top bar (consistent page names — never "Frappe HR"), live "On the clock" chip, theme + notifications. Collapses to a drawer below the responsive breakpoint; content max-width 1280px; grids use `repeat(auto-fit, minmax(min(Npx,100%),1fr))`.

**Routing & lifecycle** — plain `vue-router`; navigating unmounts the old route (no Ionic keep-alive), so **stale-data and overlay-persistence disappear by construction**. A single `router.afterEach` closes any open overlay as a backstop. Views that opt into `<keep-alive>` must declare an explicit refetch-on-activate.

**Overlay system** (`useOverlay` + `<Dialog>` / `<SideSheet>` / `<Toast>`): Vue `Teleport` to a top layer, a working focus-trap (so **native date pickers and autocompletes work inside modals**), Esc/scrim close, route-scoped (auto-dismiss on navigation). The Leave "request" is a right **side sheet** over a 32% scrim per the design.

**Data layer** — a thin `useResource` wrapper over frappe-ui's `createResource` with: central error handling (catch non-JSON/4xx/5xx → toast, never an uncaught rejection), a normalized loading/error/empty state, and cache-with-revalidate so returning to a screen shows cached data then refreshes. All whitelisted methods are **type-annotated** (HTTP type-check gotcha).

**Auth** — reuse Frappe's cookie session; a bespoke login/forgot/change-password matching the design; session boot resolves the current employee (graceful `invalid-employee` screen for non-employees).

**Theming** — tokens as CSS variables; light + dark; `prefers-color-scheme` with a manual toggle persisted per-viewer (localStorage, try/catch).

**Motion** — the HANDOFF motion spec (rise/stagger, count-up, grow bars, pulse ring, stripes, toast slide, sheet slide, calendar pop), all gated by `prefers-reduced-motion`.

**i18n** — keep the `$translate` mechanism; fix the `Select {0}` substitution; audit for unresolved placeholders.

**Build/serve** — Vite build → `hrms/public/frontend`; served at `/hrms` exactly as today (the `sites/assets/hrms → public` symlink means no `bench build`). **SW auto-update** (`skipWaiting`/`clientsClaim` + an "update available" toast) so users stop hard-refreshing.

**Repo layout** — built as a clean replacement of `frontend/` on a feature branch; the current app stays on `develop`/prod until cutover. No changes to the `hrms` Python app except additive approval endpoints.

## 5. Design system

Tokens per `HANDOFF.md §Design tokens` (backgrounds, surfaces, borders, text, Clustox green `#15803D`, warning/info/holiday, radii 10–20px, 44px min hit target). Component library to build (headless + styled):
`AppShell`, `Sidebar`, `NavItem`, `TopBar`, `Breadcrumb`, `CommandPalette (⌘K)`, `Panel/Card`, `StatCard`, `Button`, `IconButton`, `SegmentedControl`, `Pill/StatusTag`, `Dialog`, `SideSheet`, `Toast (+Undo)`, `ProgressBar`, `WeekBars`, `Calendar` (month + range picker), `DataTable` (sortable, horizontal-scroll, CSV export), `FormField` (incl. a **modal-safe date picker** — replaces the native input), `Autocomplete/Select`, `EmptyState`, `Skeleton` (fixes the blank-on-load flash), `Avatar`, `ApprovalRow`.

## 6. Screen inventory (complete makeover)

**Legend:** 🎨 designed by Hamad · ✎ design-to-match (I design). All reuse existing APIs unless noted.

**Core / Me**
- 🎨 **Home dashboard** — greeting, "On the clock" live timer, shift card (progress vs 9h, week strip, missed-punch banner), **Needs-your-review inbox (inline approve/decline + undo)**, clickable stat cards (Annual/Sick/Attendance%/My requests), quick actions grid (keyboard shortcuts), next-holiday strip, toasts. APIs: checkin, `get_attendance_timesheet`, `get_leave_balance_map`, team-request APIs, holiday list.
- 🎨 **Attendance** — Mine/Team segmented, month switcher, "Fix a punch"; KPI strip; month calendar (present/today-Live/holiday/weekend) → selected-day timeline panel; recent requests with status pills; timesheet table (`9h 38m` + mini bar, CSV export). APIs: timesheet, attendance request, shift.
- 🎨 **Leave** — list (My/Team) + **request as a right side-sheet**: leave-type cards w/ balance, quick picks, calendar range picker, full/first/second-half control, live summary (working days excl weekends+holidays, balance after), over-balance → LWOP, teammate-overlap notice, optional reason, submit count, animated success. APIs: leave balance/application, holiday list.
- ✎ **WFH requests** — list + request form + approve (reuse `set_wfh_decision`, reports-to model).
- ✎ **Expenses** — expense requests + expense claims + employee advance (list/form/multi-form), approval flow.
- ✎ **Salary & payslips** — payroll-period picker, slip list, slip detail/download.
- ✎ **People Hub** — policies/processes/contacts/culture (already built; re-skin to the new shell; `get_hub`).

**Team**
- ✎ **Approvals inbox** — unified queue across leave / WFH / expense / punch with filters, **multi-select bulk approve/reject**, and single inline actions. Extends `bulk_wfh_decision` → a general bulk endpoint; needs a unified `get_pending_approvals` + `bulk_decision` (additive backend).
- ✎ Team attendance / team leave views (reuse `team_report`, subordinate timesheet APIs, and the new team-leave CSV export).

**System**
- ✎ Login, Forgot password, Change password · Profile · Notifications · Settings · Invalid-employee · global command palette / search.

## 7. Testing strategy

- **Unit (Vitest):** composables/utils — timer/`9h 38m` format, working-days (excl weekends + public holidays), leave-balance-after math, CSV builder, date range logic.
- **Component (Vue Test Utils):** Dialog/SideSheet (focus-trap, Esc, route-dismiss), FormField date picker opens, ApprovalRow, Calendar range selection.
- **E2E (Playwright, against dev):** login → apply leave → appears Pending; check-in/out; **inline approve + bulk approve/reject**; navigation regressions for the exact QA bugs (open filter → navigate → overlay gone; revisit list → data fresh; date picker opens in modal). The 2026-12-02 QA pass is the regression baseline.
- **Per-screen visual review** on dev before it's accepted; **a11y** (focus-visible, 44px targets, reduced-motion) and a **cold-load perf** check (skeletons, no blank flash).
- CI note: repo currently has **no CI**; add a GitHub Actions job to run Vitest + Playwright on the makeover branch.

## 8. Rollout

Build the entire new app on **dev** (`frappe-dev`), screen by screen, each reviewed on dev as it lands. When all screens reach parity + E2E green + a11y/perf pass, do **one cutover deploy** to prod (bundle swap + SW auto-update so users refresh once), with the previous `frontend` bundle kept for instant rollback. Pre-cutover: full regression E2E, a staging walkthrough with HR, and a DB-safe check (no schema changes, so rollback is bundle-only).

## 9. Build phases (order; detailed tasks come from the plan)

0. **Foundation** — scaffold (Vite/Vue/router/Pinia/Tailwind/tokens), AppShell, auth, overlay+toast system, data layer, FormField w/ modal-safe date picker, test harness + first Playwright run.
1. **Home** (incl. approvals inbox + bulk approve — the priority).
2. **Attendance** (dashboard + calendar + timesheet + request-a-punch).
3. **Leave** (list + request side-sheet + approve).
4. **WFH**. 5. **Expenses** (+advance/claims). 6. **Salary**. 7. **People Hub**. 8. **Approvals inbox (unified) + team views**. 9. **System screens** (login/forgot/change-pw, profile, notifications, settings, command palette). 10. **Full QA + cutover**.

## 10. Open questions / left to builder

- **Dark-mode tokens** — HANDOFF gives light tokens only; I'll derive a dark palette to match and show it for approval.
- **Approvals backend** — confirm the unified `get_pending_approvals` + `bulk_decision` shape (additive); until then, compose the inbox from the existing per-type APIs.
- **⌘K command palette** scope — nav + quick actions v1; search over records later.
- **Pinia** vs sticking with frappe-ui resources only — default Pinia for session/UI state, resources for server data.
- Exact responsive breakpoint for sidebar→drawer (default ~1024px).
