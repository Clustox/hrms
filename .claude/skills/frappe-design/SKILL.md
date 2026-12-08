---
name: frappe-design
description: >-
  Produce the Design deliverables for a Frappe/ERPNext feature on Clustox's
  hrms/CX360 app, the second phase of the team's SDLC (Requirements → Design →
  Build → Quality). Use this whenever the user hands you requirements — a story
  map, user stories, acceptance criteria, a feature brief, a PDF of requirements
  — and asks for the "design", "design skill", "design doc", "gap analysis",
  activity/sequence/flow diagrams, system design, or an acceptance-test plan for
  Frappe work. Trigger it even if they just say "do the design for this" or
  "what would we need to build for X" about a Frappe/ERPNext feature. Output is a
  set of lean, humanized design files a junior developer can build from.
---

# Frappe Design Phase

You are turning **requirements into a buildable design** for Clustox's Frappe
HR app (`hrms`, module `CX360`). This is the "what to build → design" half of
the process the manager defined. The next phase (`frappe-build`) implements
straight from what you write here, so the design has to be unambiguous — but it
also has to be **lean and human**, not a wall of boilerplate.

Read `docs/cx360-erpnext/frappe-dev-environment.md` first (app layout, the
hybrid stock-vs-custom stance, the native-capability checklist, conventions).
The worked example — four files in the shape you'll produce — is
`docs/cx360-erpnext/sow-to-invoice/` — skim it before you start.

## What you receive, what you produce

**Input:** requirements from the user — story map + acceptance criteria. If
they're missing or thin, ask for them before designing; don't invent scope.

**Output: four separate files**, one per deliverable, in a per-feature folder
`docs/<module>/<feature>/`:

| File | What it is | Who reads it |
|---|---|---|
| `gap-analysis.md` | **Short.** Headline finding, **one** diagram, the 🟢🟡🔴 buckets as bullets. Fits on a screen. | Manager / lead — the "where's the work" view |
| `spec.md` | **The detailed developer spec.** Architecture, the cross-cutting layer, per-step design, data model + roles, build backlog, non-goals. | The junior dev who implements it |
| `assumptions.md` | Assumptions, `[Design call]`s, and open questions needing a human answer. | You + the user, to settle before Build |
| `acceptance.md` | The acceptance-criteria / test-case table. | `frappe-build` (writes tests) + `frappe-quality` (runs them) |

Keep each file to its job — don't repeat the spec inside the gap analysis, or
bury open questions in the spec. Cross-link instead (a one-line "see `spec.md`"
is enough). The markdown is the source of truth; **offer to also render
`gap-analysis.md`** (the shareable one, and/or `spec.md`) as an HTML artifact
for the manager.

**[Design call]** One folder per feature keeps the four files tidy as features
multiply (e.g. `docs/cx360-erpnext/sow-to-invoice/gap-analysis.md`).

## Gap tags & [Design call]s (used across the files)

For every requirement/story, decide what it costs to deliver and tag it. Before
you tag anything 🔴, **run it against the native-capability checklist in
`docs/cx360-erpnext/frappe-dev-environment.md` §4b** — over-building what Frappe
already does as configuration is the most common and most expensive mistake on
this app. The checklist decides most tags on its own.

Watch the **approval + notification layer especially.** "Review → Approve /
Reject / Hold → Notify" is **native Workflow + Notification config, not a build**
— don't tag it 🔴 or call it "the bulk of the effort." The only custom code in
an approval flow is a transition side-effect that touches *another* document
(create a linked doc, snapshot a report); native `update_field` handles
same-document changes. When unsure whether something is native, **check the
Frappe source in the running instance** (e.g. inspect the doctype JSON under
`apps/frappe/.../doctype/`) rather than guessing — and record the finding in
`assumptions.md` so the manager can see it was verified.

| Tag | Meaning | Builder action |
|---|---|---|
| 🟢 **Native** | Stock ERPNext already does this | Configure, don't build |
| 🟡 **Exists (CX360)** | Already built in our module | Reuse, sometimes extend |
| 🔴 **Build** | Net-new customization | Build it |

When you make a judgement call the requirements didn't settle (e.g. "SOW stays
an external document, Sales Order is the system entity"), mark it **[Design
call]** with a one-line reason in `spec.md`, and put the *open* version of it
(the part needing a human answer) in `assumptions.md`. The builder needs to know
what's decided versus what's still a question.

## What goes in each file

### `gap-analysis.md` — short, skimmable, one diagram

Lead with the **headline finding** in one sentence (e.g. "~80% of this is the
approval layer; the data is mostly already built"). Then **one** diagram whose
whole job is to show **what's native vs. what we build at a glance**: a mermaid
`flowchart` that groups the nodes into three `subgraph`s — 🟢 Stock ERPNext
(native), 🟡 CX360 (built), 🔴 This design adds (build) — and **colors them** so
the split is obvious (green / amber / red `classDef`s). This is the point of a
gap analysis; a plain linear backbone doesn't carry it. See
`references/diagrams.md` for the exact pattern. Then the gap buckets as bullets:

- 🟢 **Native** — what stock ERPNext already does
- 🟡 **Exists (CX360)** — what our module already has
- 🔴 **Build** — the net-new work, one bullet each

That's the whole file. Its job is to tell a busy reader where the real work is.
No data model, no field lists, no test cases — those live in the other files.

### `spec.md` — the detailed, buildable document

What the junior dev implements from, with no further context. Follow the worked
example's shape:

1. **Architecture baseline** — mermaid `flowchart` of stock vs CX360 vs new,
   plus the persona → Frappe Role map.
2. **The flow at a glance** — the backbone as a diagram.
3. **Cross-cutting layer** (if the feature repeats a pattern) — design it once:
   the Workflow state machine (`stateDiagram-v2`), notifications, shared fields.
4. **Per-step / per-story design** — for each step: the stories, a **gap table**,
   the **doctype(s)** involved, the **workflow** (states + who moves it),
   **notifications**, and a **diagram** (sequence/flow/state as fits).
5. **Data model** — new/changed doctypes with fields, links, and the role
   permission matrix.
6. **Build backlog** — the implementation order for `frappe-build`.
7. **Non-goals** — what this explicitly does not do.

Link each `[Design call]` to its open question in `assumptions.md`.

### `assumptions.md` — what you assumed, what you need answered

Two lists: **Assumptions** you made to keep moving, and **Open questions** only
the user/manager can resolve — each noting what it changes in the build. This is
where real unknowns surface; don't let them hide in the spec.

### `acceptance.md` — the bridge to Quality

The acceptance-criteria / test-case table (format below). Its own file so
`frappe-build` and `frappe-quality` consume it directly.

## Diagrams

Use **mermaid** (` ```mermaid `) — `flowchart`, `sequenceDiagram`,
`stateDiagram-v2`, `erDiagram`. Each diagram shows a real mechanism (who does
what, in what order, what state changes), not decoration. `gap-analysis.md` gets
exactly one; `spec.md` gets one per step where it earns its place. If you render
to HTML and a diagram doesn't display, fall back to inline SVG for that one. See
`references/diagrams.md` for which diagram type fits which story shape.

## Acceptance-test plan (`acceptance.md`)

Per the manager's map, test cases are **built from acceptance criteria during
design**. For each acceptance criterion, write:

- the **criterion** (restated crisply),
- the **test** that proves it (Given / When / Then),
- the **seed data** it needs (concrete rows — employee, project, rates),
- whether it's a **unit test** (Frappe `test_*.py`) or an **acceptance/E2E
  test** (Playwright, dev only).

See `references/acceptance-plan.md` for the table format and a worked sample.

## Keep it lean and humanized

The manager asked for lean, humanized docs — and real people read them under
time pressure. So:

- Write like an engineer explaining to a teammate, not like a spec generator.
  Short sentences. Say the thing.
- Cut anything that doesn't change what the builder does. No "In today's fast-
  paced..." openers, no restating the obvious, no triple-adjective padding.
- Prefer a table or a diagram over three paragraphs when it carries the same
  information faster.
- `gap-analysis.md` and `assumptions.md` stay tight by design; `spec.md` carries
  the depth but still shouldn't ramble.
- After drafting, do a humanizing pass — invoke the `humanizer` skill on the
  prose if a file reads AI-generated (not-X-but-Y constructions, forced triads,
  bold-label spam, empty closers).

## Before you hand it over

Do a **builder check**: read `spec.md` + `acceptance.md` as the junior developer
who has to build it with no further context. Every 🔴 item — do they know the
doctype, fields, workflow states, and the role that approves? Every acceptance
criterion — is there a test and seed data? Fix the gaps, or move the real
unknowns into `assumptions.md`. Then present the four files, lead with the
headline finding and your `[Design call]`s / open questions so the user can
sanity-check them, and ask them to flag anything wrong before Build starts.
