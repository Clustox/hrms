# People Hub v3 Implementation Plan

> **For agentic workers:** Execute task-by-task with TDD. Frontend tests via `npm test` (vitest), backend via pytest/bench console. Steps use `- [ ]`.

**Goal:** Add three HR-requested changes to the live People Hub tab in the `/hrms` PWA: view-only policy PDFs, an Upcoming Events + Upcoming Holidays section, and an auto-advancing culture photo slider.

**Architecture:** Backend adds one new `People Hub Event` doctype (HR-managed in Desk, same pattern as Policy/Process/Photo) surfaced through the existing `get_hub` aggregator. Frontend adds three pieces to `frontend-next/src/views/PeopleHub.vue`: a credentialed pdf.js canvas viewer for policies (no download/print), a two-column Events|Holidays block before Policies, and a photo slider before "Who to ask" (replacing the bottom gallery grid). Holidays reuse the existing `hrms.api.get_holidays_for_employee`; the Home page's single "Next public holiday" banner is removed.

**Tech Stack:** Frappe/ERPNext (Python), Vue 3 PWA (`frontend-next/`, vitest), Tailwind, `pdfjs-dist` (new dep).

**Spec:** this document (combined design + plan).

## Decisions (approved by Hamad 2026-12-29)

1. **View-only policies** = in-app pdf.js viewer; download, print, and right-click disabled. Deterrent-level — a determined user can still screenshot/grab the blob; this is understood and accepted.
2. **Events** = new `People Hub Event` doctype, HR enters events in the Frappe Desk.
3. **Culture slider** reuses existing `People Hub Photo` records; it goes before "Who to ask"; the old bottom grid gallery is removed (photos appear once, as the slider).
4. **Holidays** move off the Home page into People Hub: the next upcoming holidays (reuse `get_holidays_for_employee`), shown parallel to Events, before Policies/Processes.

## Final section order in PeopleHub.vue

1. Cover (unchanged)
2. People & Culture team org chart (unchanged)
3. **Upcoming Events | Upcoming Holidays** (NEW, two-column parallel grid)
4. Policies | Processes (Policies tiles now open the in-app viewer; Processes unchanged)
5. **Culture photo slider** (NEW)
6. Who to ask (unchanged)
7. ~~Gallery grid~~ (REMOVED — superseded by the slider)

## Global Constraints

- Private files stay `is_private=1`; `get_hub` stays permission-gated (never `frappe.get_all` for user-facing content). New Event records returned only when `published=1` and the caller passes the People Hub read gate.
- New doctype must ship as: doctype JSON + `setup/permissions/rights_matrix.json` entry + Desk workspace fixture + repo fixture; deploy needs `bench clear-cache` BEFORE `migrate` and a Module Def present (per [[hrms-people-hub]] gotchas).
- No secrets or PII widened. pdf.js worker loads lazily (only when a policy is opened).
- Deploy target is prod (AWS) + `develop`, via the standard PWA process; **screenshots shown to Hamad for approval before any prod deploy.**

## Review Focus

- **iOS standalone PWA PDF viewing** — the known risk. The viewer must fetch with the session cookie and render to canvas (no `/private/files` bare link, no native iframe viewer). Verify on an iOS-sized viewport in the browser preview. (Covered by Task F1 manual preview; pdf.js canvas path is platform-independent.)
- **Policy with no document** — a tile with `document == ""` must not open an empty viewer; it renders as a non-clickable tile. (Task F1 test.)
- **Empty events / all-past events** — Upcoming Events section hidden or shows an empty-state, never a broken row. (Task F2 test.)
- **Holidays endpoint returns past + future** — the view must filter to `holiday_date >= today` and cap the count. (Task F2 `upcomingHolidays` test.)
- **Fewer than 2 photos** — slider must not auto-advance / crash with 0 or 1 photo; hidden when empty. (Task F3 test.)

---

## Task B1: `People Hub Event` doctype + `get_hub` wiring

**Files:**
- Create: `hrms/people_hub/doctype/people_hub_event/{__init__.py,people_hub_event.json,people_hub_event.py}`
- Modify: `hrms/people_hub/api.py` (add `EVENT_FIELDS`, `events` in payload)
- Modify: `setup/permissions/rights_matrix.json` (add People Hub Event, same grants as Photo)
- Modify: `hrms/people_hub/workspace/people_hub/people_hub.json` (add Event to the workspace links)
- Test: `hrms/people_hub/tests/test_people_hub.py`

**Interfaces:**
- Produces: `get_hub()["events"]` = list of `{name, title, event_date, end_date, location, description}` where `published=1` and `event_date >= today`, ordered `event_date asc`. Consumed by Task F2.

- [ ] **Step 1 — Write failing test.** In `test_people_hub.py`, add `test_get_hub_returns_upcoming_published_events`: create two Event docs (one future published, one past published, one future unpublished); assert `get_hub()["events"]` contains only the future published one, with `title`/`event_date`.
- [ ] **Step 2 — Run, verify fail** (doctype/field missing).
- [ ] **Step 3 — Create the doctype** `People Hub Event`: fields `title` (Data, reqd, in_list_view), `event_date` (Date, reqd, in_list_view), `end_date` (Date, optional), `location` (Data, optional), `description` (Small Text, optional), `published` (Check, default 0, in_list_view), `sort_order` (Int). Module "People Hub". Mirror `people_hub_photo.json` structure/permissions exactly (HR Manager/HR User write, read via Employee/ESS as granted in rights_matrix). Add the trivial `.py` controller class.
- [ ] **Step 4 — Wire `api.py`:** add `EVENT_FIELDS = ["name","title","event_date","end_date","location","description"]`; after photos, `events = frappe.get_list("People Hub Event", filters={"published":1, "event_date":[">=", frappe.utils.today()]}, fields=EVENT_FIELDS, order_by="event_date asc, sort_order asc")`; include `"events": events` in the return (and in the early permission-denied empty return).
- [ ] **Step 5 — rights_matrix + workspace + fixture** entries for People Hub Event (copy Photo's).
- [ ] **Step 6 — Run tests, verify pass.** `test_people_hub.py` green.
- [ ] **Step 7 — Commit** `feat(people-hub): add People Hub Event doctype + get_hub events`.

## Task F1: In-app view-only policy PDF viewer

**Files:**
- Create: `frontend-next/src/components/people/PdfViewer.vue`
- Create: `frontend-next/src/components/people/__tests__/PdfViewer.test.js`
- Modify: `frontend-next/src/views/PeopleHub.vue` (policy tile → opens viewer, not `<a target=_blank>`)
- Modify: `frontend-next/package.json` (add `pdfjs-dist`)

**Interfaces:**
- Produces: `<PdfViewer :url :title @close />` — fetches `url` with `credentials:"include"`, renders pages to `<canvas>` via pdfjs, no toolbar, `@contextmenu.prevent`. Consumed by PeopleHub policy tiles.

- [ ] **Step 1 — Add dep.** `npm i pdfjs-dist` (pin a current 4.x). Configure the worker via `import * as pdfjs from "pdfjs-dist"` + `pdfjs.GlobalWorkerOptions.workerSrc = new URL("pdfjs-dist/build/pdf.worker.min.mjs", import.meta.url).href`.
- [ ] **Step 2 — Write failing test** `PdfViewer.test.js`: mock `pdfjs.getDocument` to resolve a 2-page stub and mock `fetch`; mount `PdfViewer` with a `url`; assert it calls `fetch(url, {credentials:"include"})`, renders 2 canvases, has no element with `data-testid="download"`/`print`, and emits `close` on the close button. (Mock canvas `getContext`.)
- [ ] **Step 3 — Run, verify fail.**
- [ ] **Step 4 — Implement `PdfViewer.vue`:** overlay (reuse `SideSheet` or a full-screen modal), credentialed fetch → `arrayBuffer` → `pdfjs.getDocument({data})` → render each page to a canvas; a page counter; `@contextmenu.prevent` on the container; no download/print/open controls; Escape + close button. Loading + error states.
- [ ] **Step 5 — Wire PeopleHub:** policy tiles become buttons; clicking one with a `document` sets `activePolicy`; `<PdfViewer v-if="activePolicy" :url="activePolicy.document" :title="activePolicy.title" @close>`. A policy with no `document` stays a non-clickable tile.
- [ ] **Step 6 — Run tests, verify pass.**
- [ ] **Step 7 — Commit** `feat(people-hub): view-only in-app PDF viewer for policies`.

## Task F2: Upcoming Events + Upcoming Holidays section

**Files:**
- Modify: `frontend-next/src/utils/peopleHub.js` (add `upcomingHolidays(list, today, max)`)
- Modify: `frontend-next/src/utils/__tests__/peopleHub*.test.js` (or the existing peopleHub test file)
- Modify: `frontend-next/src/views/PeopleHub.vue` (new section #3, fetch holidays)

**Interfaces:**
- Consumes: `get_hub().events` (Task B1); `hrms.api.get_holidays_for_employee` (existing).
- Produces: `upcomingHolidays(holidays, todayISO, max=5)` → next `max` holidays with `holiday_date >= todayISO`, sorted asc, each `{holiday_date, description, label}`.

- [ ] **Step 1 — Write failing test** for `upcomingHolidays`: given past+future holidays, returns only future, sorted, capped at `max`, with a formatted `label`.
- [ ] **Step 2 — Run, verify fail.**
- [ ] **Step 3 — Implement `upcomingHolidays`.**
- [ ] **Step 4 — PeopleHub:** add a resource for `get_holidays_for_employee` (needs the employee id, as Home does via session); add the two-column section before Policies: left = Upcoming Events (from `hub.events`, show title/date/location, empty-state when none), right = Upcoming Holidays (from `upcomingHolidays`, empty-state when none). Styled parallel to the Policies/Processes grid.
- [ ] **Step 5 — Component test** (PeopleHub mount): with mocked `get_hub` events + holidays, both columns render; with none, empty-states show.
- [ ] **Step 6 — Run tests, verify pass.**
- [ ] **Step 7 — Commit** `feat(people-hub): upcoming events + holidays section`.

## Task F3: Culture photo slider (replaces bottom gallery)

**Files:**
- Create: `frontend-next/src/components/people/PhotoSlider.vue`
- Create: `frontend-next/src/components/people/__tests__/PhotoSlider.test.js`
- Modify: `frontend-next/src/views/PeopleHub.vue` (slider before "Who to ask"; remove the bottom Gallery `<section>`)

**Interfaces:**
- Produces: `<PhotoSlider :photos />` — auto-advances every ~5s (pausable on hover), prev/next controls, dots, caption overlay; hidden by caller when `photos.length === 0`; does not auto-advance with a single photo.

- [ ] **Step 1 — Write failing test** `PhotoSlider.test.js`: with 3 photos, first is shown; advancing (fake timers) moves to the next and wraps; with 1 photo no timer is set; prev/next buttons change the active index.
- [ ] **Step 2 — Run, verify fail.**
- [ ] **Step 3 — Implement `PhotoSlider.vue`** (CSS transform/opacity transition; `setInterval` guarded by `photos.length > 1`; cleared on unmount; `prefers-reduced-motion` respected).
- [ ] **Step 4 — PeopleHub:** insert `<section v-if="photos.length"><PhotoSlider :photos/></section>` right before "Who to ask"; delete the bottom Gallery `<section data-testid="gallery">`.
- [ ] **Step 5 — Run tests, verify pass** (update/remove any gallery-grid assertion in PeopleHub tests).
- [ ] **Step 6 — Commit** `feat(people-hub): auto-advancing culture photo slider`.

## Task F4: Remove the Home-page "Next public holiday" banner

**Files:**
- Modify: `frontend-next/src/views/Home.vue` (remove the `nextHoliday` banner markup; keep `holidays` resource — still used by the calendar/working-days logic).
- Modify: `frontend-next/src/views/__tests__/*Home*` if any assert the banner.

- [ ] **Step 1 — Check** whether a Home test asserts the banner; if so make it RED by intent (remove the assertion / add one that the banner is gone).
- [ ] **Step 2 — Remove** the `<!-- Next holiday -->` block and the now-unused `nextHoliday` computed (leave `holidays`/`holidayDates` — the calendar needs them).
- [ ] **Step 3 — Run tests, verify pass.**
- [ ] **Step 4 — Commit** `feat(home): move upcoming holidays to People Hub`.

## Task V1: Visual verification + screenshots (gate before deploy)

- [ ] Build: `npm run build` (must pass clean).
- [ ] Stand up the vite dev server with a small dev fixture (mock `get_hub` with 3 policies incl. a PDF, 3 events, 4 photos, + mock holidays) so all three features render.
- [ ] Capture screenshots (desktop + mobile viewport): the Events/Holidays section, a policy open in the view-only viewer (no toolbar), the culture slider, and the Home page without the holiday banner.
- [ ] Send screenshots to Hamad. **STOP for approval.**

## Task D1: Deploy (only after screenshot approval)

- [ ] Backend on prod: copy module changes, `bench clear-cache` → `bench migrate` (creates Event doctype), `reload_doc` the new doctype, verify `get_hub` returns `events`.
- [ ] Frontend: rebuild with `VITE_ROUTER_BASE=/hrms`, copy `hrms_next.html→hrms.html`, scp + `docker cp` the bundle, `clear-website-cache` (per [[hrms-pwa]] deploy process).
- [ ] Push branches: `origin/people-makeover-no-ats` (or a new feature branch) + merge to `origin/develop`.
- [ ] Smoke-test the live `/hrms` People Hub as an authed user; confirm a policy opens view-only and HR can add an Event in Desk.
- [ ] Update `HRMS_WORK_STATUS.md` + memory.

## Final review

Whole-branch review (fresh reviewer, most capable model) against this plan's Review Focus before merge to develop.
