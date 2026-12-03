# SOW to Invoice — Developer Spec

**Requirements:** "SOW to Invoice – Story Maps" (@Muz, 7 Nov 2026) · **Module:** CX360 (`hrms`)
**Audience:** the developer implementing this. Read `docs/cx360-erpnext/frappe-dev-environment.md` first.
**Siblings:** [`gap-analysis.md`](gap-analysis.md) · [`assumptions.md`](assumptions.md) · [`acceptance.md`](acceptance.md)

Every step has the same shape: **someone initiates a document → someone reviews it → Approve / Reject / Hold → the system notifies.** So §3 configures that mechanism once — native Frappe **Workflow** + **Notification** — and the steps reuse it.

---

## 1. Architecture baseline

```mermaid
flowchart LR
  subgraph Stock["Stock ERPNext (🟢 native)"]
    CUST[Customer / Item / Payment Terms]
    SO[Sales Order]
    PRJ[Project + Tasks]
    TS[Timesheet]
    SI[Sales Invoice]
  end
  subgraph CX["CX360 (🟡 built)"]
    RA[Resource Allocation]
    ERC[Employee Rate Card]
    CS[Cost Sheet report]
  end
  subgraph New["This design adds (🔴)"]
    WF[Workflow + Notification layer]
    BUD[Project Budget]
    REQ[Resource Requisition / Change Request]
    BRUN[Month-End Billing Run]
    CSR[Cost Sheet Request]
  end
  CUST --> SO --> PRJ
  BUD --> PRJ
  PRJ --> REQ --> RA
  RA --> TS --> SI
  RA --> CS
  ERC --> CS
  WF -.governs.-> SO
  WF -.governs.-> BUD
  WF -.governs.-> TS
  WF -.governs.-> SI
  classDef native fill:#d8f0dd,stroke:#5aa06a,color:#12331c;
  classDef built  fill:#fdecc8,stroke:#e0a23c,color:#3a2a08;
  classDef build  fill:#f7d6d6,stroke:#cf5b5b,color:#3a0f0f;
  class CUST,SO,PRJ,TS,SI native;
  class RA,ERC,CS built;
  class WF,BUD,REQ,BRUN,CSR build;
```

**Personas → Frappe Roles** (`System` = scheduled job / server script, no role):

| Persona | Role | Abbrev |
|---|---|---|
| Director of Engineering | `Director of Engineering` | DOE |
| Engineering Manager | `Engineering Manager` | EM |
| Resource Manager | `Resource Manager` | RM |
| Finance Manager | `Finance Manager` | FM |
| Account Executive | `Account Executive` | AE |
| Head of Sales | `Head of Sales` | HoS |
| Sales Executive | `Sales Executive` | SE |

## 2. The flow at a glance

```mermaid
flowchart LR
  A["1 · Hands Off"] --> B["2 · Budgeting"] --> C["3 · Staffing"] --> D["4 · Month-End Timesheet"]
  D --> E["5 · Cost Sheet"]
  D --> F["6 · Invoices"]
  E -. profitability .-> F
```

## 3. Cross-cutting layer — configure once (native) 🟢

This is **stock Frappe, not custom code** — verified against the Frappe source
(`apps/frappe/frappe/workflow` and `.../email/doctype/notification`; see
[`assumptions.md`](assumptions.md) → Native capability check). Set it up once as
configuration; every step reuses it.

### 3.1 Approval via the native **Workflow** doctype

One Workflow per reviewable document, all sharing this state machine:

```mermaid
stateDiagram-v2
  [*] --> Draft
  Draft --> Pending_Review: Submit for Review (initiator)
  Pending_Review --> Approved: Approve (reviewer role)
  Pending_Review --> Rejected: Reject (reviewer role)
  Pending_Review --> On_Hold: Hold (reviewer role)
  On_Hold --> Pending_Review: Resume (reviewer role)
  Rejected --> Draft: Revise (initiator)
  Approved --> [*]
```

All config, no code:
- States `Draft`, `Pending Review`, `Approved`, `Rejected`, `On Hold` (omit Hold where unneeded). Each maps to a `docstatus` and per-role `allow_edit` via **Workflow Document State**.
- Transitions are **role-gated** by the `allowed` field on **Workflow Transition**; `allow_self_approval` blocks approving your own doc.
- Frappe auto-manages the `workflow_state` field. Add a `review_comment` (Small Text) and make it **required on Reject/Hold via the transition `condition`** (e.g. `doc.review_comment`) — still config, not a hook.

### 3.2 Notification via the native **Notification** doctype

Every "Notify / Send email to X" story is one Notification record — config, not Python `sendmail`:
- **Event = Value Change** on `workflow_state` (fires when it becomes Approved/Rejected/etc.), scoped by a `condition`.
- **Recipients** by role or by a doc field (initiator / `owner`); Jinja `subject` + `message`; channel = Email / Slack / System Notification.

### 3.3 What still needs code 🔴

Native `update_field` only sets a field on the *same* document. When a transition must touch **another** document, that's a small script — a `doc_events` handler keyed on `workflow_state`, or a Server Script:
- Requisition approved → create a Resource Allocation.
- Change Request approved → update / release the RA.
- Cost Sheet Request approved → generate + snapshot the Cost Sheet.

These are the only custom pieces of the approval flow; everything else above is configuration.

---

## 4. The six steps

### Step 1 — Hands Off (Sales ↔ Finance)

| Story | Tag | Note |
|---|---|---|
| Receive SOW (hard / email) | 🟢 | Attach file to the Sales Order |
| Create Sales Order — Service, Customer, Project, Payment Terms | 🟢 | Native; configure |
| Review Sales Order — Approve/Reject/Hold | 🟢 | Workflow on Sales Order (config) |
| Notify — email DOE, email FM | 🟢 | Notification on SO Approved (config) |

**Doc:** stock **Sales Order** (+ workflow fields). **Reviewer:** see **OQ-1** (map says Sales; earlier call said FM).

```mermaid
sequenceDiagram
  actor Fin as Finance (FM/AE)
  actor Rev as SO reviewer (OQ-1)
  participant Sys as System
  Fin->>Sys: Create Sales Order (Customer, Item, Project, Terms)
  Fin->>Sys: Submit for Review
  Sys->>Rev: Notify "SO pending review"
  Rev->>Sys: Approve / Reject / Hold
  Sys->>Sys: Notify DOE + FM
```

### Step 2 — Project Budgeting

| Story | Tag | Note |
|---|---|---|
| Budget Request — Initiate, Assign EM (DOE) | 🔴 | **Project Budget** doc; DOE initiates, assigns an EM |
| Create Budgeting — Budgeting, Send for Review (EM) | 🔴 | Restore thin **Project Budget** doctype (recoverable from git); review/notify is 🟢 config |
| Review & Approve — Approve/Reject, Notify EM (DOE) | 🟢 | Workflow + Notification (config) |

**Doc:** **Project Budget** (restore). **Reviewer:** DOE.
Recover schema: `git show <rev>~1:hrms/cx360/doctype/project_budget/project_budget.json` — fields: `project`, `project_value`, `resource_lines` (child: designation, quantity, basis, rate, duration, line_cost), `other_costs`, `budgeted_cost`, `budgeted_profit`. See **OQ-3** for scope.

### Step 3 — Staffing

| Story | Tag | Note |
|---|---|---|
| Requisition — Create Request for Team (EM) | 🔴 | New **Resource Requisition** |
| Allocation — Approve & allocate, Notify EM + Employees (RM) | 🟡+🟢 | **Resource Allocation** exists; approve/notify is Workflow+Notification config. The *allocate* action (create RA from the requisition) is a 🔴 transition side-effect |
| Change Request — Create, Update Allocated Resource, Release Resource, Notify RM (EM) | 🔴 | New **Resource Change Request** doctype; on approval a script updates/releases the RA |
| Review — Approve/Reject, Notify Employee + EM (RM) | 🟢 | Workflow + Notification (config) |

```mermaid
stateDiagram-v2
  [*] --> Requisition: EM creates
  Requisition --> Allocated: RM approves & allocates (→ Resource Allocation)
  Allocated --> ChangeRequested: EM raises Change Request
  ChangeRequested --> Allocated: RM approves (update / release RA)
  Allocated --> [*]: project ends / resource released
```

### Step 4 — Month-End Timesheet

| Story | Tag | Note |
|---|---|---|
| Initiate Projects — List, Send for review (DOE) | 🔴 | **Month-End Billing Run** lists billable projects |
| Review Projects — Accept/Reject (FM / SE) | 🟢 | Workflow on the run (config) |
| Billing Request — Create, Send to EM (DOE) | 🔴 | Billing Request linked to the run |
| Generate Timesheet — Fill, Send for Review (EM) | 🟡 | Stock **Timesheet**; add review workflow |
| Review Timesheet — Approve/Reject, Notify Sales & Finance (DOE) | 🟡+🟢 | Stock Timesheet; review + notify is Workflow + Notification (config) |

**Docs:** **Month-End Billing Run** (new; one per month, gathers projects + billing requests), stock **Timesheet** (+ workflow). **Respect `timesheet_hooks.py`** — billable time still needs an active Resource Allocation.

### Step 5 — Cost Sheet

| Story | Tag | Note |
|---|---|---|
| Initiate Request — Create Request for allocation (RM) | 🔴 | New **Cost Sheet Request** |
| Review Request — Approve/Reject (EM) | 🟢 | Workflow (config) |
| Generate Cost Sheet & Notify (System) | 🔴+🟢 | Snapshot generation on approval is a 🔴 script; the notify is 🟢 Notification config |

**[Design call] Materialise on approval** (see **OQ-2**). The Cost Sheet is a live Script Report today; an approval step needs a fixed artifact. On request-approval, snapshot the report into a stored **Cost Sheet** doc (date range + per-allocation rows) and notify RM + EM.

### Step 6 — Invoices

| Story | Tag | Note |
|---|---|---|
| Prepare Invoice — Create, Send (AE) | 🟢 | Stock **Sales Invoice** from Timesheet/SO |
| Review — Approve, Reject or Share feedback (DOE) | 🟡+🟢 | Stock Sales Invoice; review workflow + `review_comment` (config) |
| Notify — Notify DOE (System) | 🟢 | Notification (config) |

```mermaid
sequenceDiagram
  actor AE as Account Executive
  actor DOE
  participant Sys as System
  AE->>Sys: Create Sales Invoice (from Timesheet/SO)
  AE->>Sys: Submit for Review
  Sys->>DOE: Notify "invoice pending"
  DOE->>Sys: Approve / Reject + feedback
  Sys->>DOE: Notify result
```

---

## 5. Data model

**New doctypes (🔴):**

| Doctype | Key fields | Links | Reviewer |
|---|---|---|---|
| Project Budget (restore) | project, project_value, resource_lines (child), other_costs, budgeted_cost, budgeted_profit, workflow_state | Project | DOE |
| Resource Requisition | project, roles_needed (child: designation, qty, start, duration), workflow_state | Project | RM |
| Resource Change Request | resource_allocation, change_type (Update/Release), new_pct/new_dates, reason, workflow_state | Resource Allocation | RM |
| Month-End Billing Run | month, projects (child), billing_requests (child), workflow_state | Project(s) | FM/SE |
| Cost Sheet Request | from_date, to_date, project (optional), workflow_state | Project | EM |
| Cost Sheet (snapshot) | from_date, to_date, rows (child: employee, allocation, days, cost) | Cost Sheet Request | — (generated) |

**Extended (🟡 add workflow fields):** Sales Order, Timesheet, Sales Invoice, Resource Allocation → `workflow_state`, `review_comment`.

**Role permissions (summary):** DOE & EM create/approve budgets and timesheets; RM owns allocation; FM/SE review orders and projects; AE prepares invoices; DOE approves them. (Full matrix to be set on each doctype's Role Permissions.)

## 6. Build backlog (order for `frappe-build`)

1. **Configure the native approval layer** (no framework code) — the 7 Roles, a Workflow + the Notifications per reviewable doc, `review_comment` field + reject condition.
2. **Step 1** — Sales Order workflow + notifications (resolve **OQ-1** first).
3. **Step 3** — Resource Requisition + RA workflow + Change Request (highest net-new value).
4. **Step 2** — restore Project Budget + workflow.
5. **Step 4** — Month-End Billing Run + Timesheet workflow.
6. **Step 5** — Cost Sheet Request + snapshot generation.
7. **Step 6** — Sales Invoice workflow + notification.

Each is a vertical slice with its own tests from [`acceptance.md`](acceptance.md).

## 7. Non-goals

- No payroll; no commission-payout changes (commission engine stays as-is).
- No new rate-card mechanics — cost on Employee Rate Card, billing on SO/allocation rate.
- No migration of historical SOWs — SOW stays an external attachment.
- No changes to biometric/attendance or leave subsystems.
