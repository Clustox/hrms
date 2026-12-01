# Clustox People Hub — HR Guide

The **People Hub** is the HR home tab every employee sees in the Frappe HR app
(`/hrms`), right after **Home**. It shows four things, plus a banner at the top:

- **Policies** — company policy documents (PDFs) employees can view or download.
- **Processes** — step-by-step guides, with buttons linking to the related forms.
- **Points of Contact** — who to reach in HR, Admin, Finance and IT.
- **Culture** — a photo gallery of events and team moments.

You maintain all of this yourself from the **Frappe Desk** — no developer needed.
Employees only read; they never see the Desk.

---

## Where to manage it

1. Open the Desk (the admin side): **`https://<your-hrms-url>/app`**.
2. In the left sidebar, open the **People Hub** workspace. You'll see links to:
   **Banner / Settings, Policies, Processes, Points of Contact, Culture Photos.**

Only HR (and admins) can see this workspace and edit content.

> **The Published switch.** Every item (policy, process, contact, photo) has a
> **Published** checkbox, on by default. Tick it off to hide an item from
> employees while you prepare it, and tick it on when it's ready. Nothing shows
> to employees until it's **Published**.

> **Files are private automatically.** Any PDF or photo you attach is made
> private for you — only signed-in employees can open it; it's never public on
> the internet. You don't need to do anything.

---

## Add or replace a Policy

1. People Hub workspace → **Policies** → **+ Add People Hub Policy**.
2. Fill in:
   - **Title** (required) — e.g. "Leave Policy".
   - **Category** — HR / IT / Finance / Admin / General (used for grouping + search).
   - **Summary** — one line shown under the title and used by search.
   - **Document** (required) — attach the policy file. **It must be a PDF.**
     (Export Word/Excel to PDF first — the "View in browser" only works for PDFs.)
   - **Effective Date** — optional.
   - **Sort Order** — optional number to control the order (lower shows first).
3. Make sure **Published** is ticked, then **Save**.

**To replace a policy document:** open the policy, remove the old attachment,
attach the new PDF, Save. The title/link stay the same for employees.

---

## Add a Process

1. People Hub workspace → **Processes** → **+ Add People Hub Process**.
2. Fill in:
   - **Title** (required) — e.g. "Apply for leave".
   - **Category**, **Summary** — as above.
   - **Steps / Guide** (required) — write the step-by-step instructions in the
     rich-text editor.
   - **Related Links** — add rows linking to the forms employees need. Each row
     has a **Label** (e.g. "Open Leaves") and a **URL / Route** (e.g. `/hrms/leaves`
     for an in-app page, or a full `https://…` link for an external form).
3. **Published** on → **Save**.

---

## Add a Point of Contact

1. People Hub workspace → **Points of Contact** → **+ Add People Hub Contact**.
2. Fill in:
   - **Department** (required) — HR / Admin / Finance / IT (contacts are grouped by this).
   - **Name** (required), **Role** (required) — e.g. "Ayesha Shahid", "HR Business Partner".
   - **Email**, **Phone** — shown as tap-to-email / tap-to-call.
   - **Photo** — attach a headshot (optional; a circle with initials shows if none).
   - **Sort Order** — optional ordering within the department.
3. **Published** on → **Save**.

---

## Upload Culture photos

1. People Hub workspace → **Culture Photos** → **+ Add People Hub Photo**.
2. Fill in:
   - **Image** (required) — the photo.
   - **Caption** — optional.
   - **Event / Album** — e.g. "Eid 2026" (photos are grouped by this on the page).
   - **Event Date**, **Sort Order** — optional.
3. **Published** on → **Save**. Repeat for each photo (one record per photo).

Tip: give all photos from the same event the **exact same Event / Album** name so
they group together.

---

## Edit the banner / tagline

1. People Hub workspace → **Banner / Settings**.
2. Set:
   - **Tagline** — the big headline on the banner.
   - **Subtitle** — a supporting line (optional).
   - **Banner Image** — a culture photo that fills the banner background (optional).
3. **Save**. There's only one Settings record — you edit it, you don't add new ones.

---

## Field reference (to gather content before you start)

| Section | Fields to collect |
|---|---|
| Banner | tagline, subtitle, one banner image |
| Policy | title, category, summary, **PDF file**, effective date |
| Process | title, category, summary, step-by-step text, related-form links (label + URL) |
| Contact | department, name, role, email, phone, photo |
| Culture | photos, each with an event/album name (+ optional caption/date) |

---

*Questions or anything missing? Contact the HR systems team.*
