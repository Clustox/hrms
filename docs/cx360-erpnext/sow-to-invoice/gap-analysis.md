# SOW to Invoice — Gap Analysis

**Requirements:** "SOW to Invoice – Story Maps" (@Muz, 7 Nov 2026) · **Module:** CX360 (`hrms`)
**Siblings:** [`spec.md`](spec.md) · [`assumptions.md`](assumptions.md) · [`acceptance.md`](acceptance.md)

## Headline

**The approval + notification layer is native Frappe, not a build.** Every "Review → Approve / Reject / Hold → Notify" is stock **Workflow** + **Notification** — configuration, not code (verified against the Frappe source; see [`assumptions.md`](assumptions.md) → Native capability check). The data and happy path are already there too: stock ERPNext carries the Sales Order, Project, Timesheet, and Sales Invoice; CX360 already has Resource Allocation, the Employee Rate Card, and the Cost Sheet report. **The real custom work is small: ~6 new doctypes plus a few "on approval, do X" scripts.**

## What's native vs. what we build

Green = native Frappe/ERPNext (configure). Amber = already built in CX360 (reuse). Red = net-new code.

```mermaid
flowchart LR
  subgraph New["🔴 This design adds (build)"]
    BUD[Project Budget]
    REQ[Resource Requisition / Change Request]
    BRUN[Month-End Billing Run]
    CSR[Cost Sheet Request]
    FX["Transition side-effect scripts<br/>(create RA, snapshot Cost Sheet)"]
  end
  subgraph CX["🟡 CX360 (built — reuse)"]
    RA[Resource Allocation]
    ERC[Employee Rate Card]
    CS[Cost Sheet report]
  end
  subgraph Stock["🟢 Native Frappe/ERPNext (configure)"]
    WF["Workflow + Notification<br/>(Approve/Reject/Hold + Notify)"]
    CUST[Customer / Item / Payment Terms]
    SO[Sales Order]
    PRJ[Project + Tasks]
    TS[Timesheet]
    SI[Sales Invoice]
  end
  CUST --> SO --> PRJ
  BUD --> PRJ
  PRJ --> REQ --> RA
  RA --> TS --> SI
  RA --> CS
  ERC --> CS
  WF -. governs .-> SO
  WF -. governs .-> BUD
  WF -. governs .-> TS
  WF -. governs .-> SI
  FX -. fires on approval .-> RA
  classDef native fill:#d8f0dd,stroke:#5aa06a,color:#12331c;
  classDef built fill:#fdecc8,stroke:#e0a23c,color:#3a2a08;
  classDef build fill:#f7d6d6,stroke:#cf5b5b,color:#3a0f0f;
  class WF,CUST,SO,PRJ,TS,SI native;
  class RA,ERC,CS built;
  class BUD,REQ,BRUN,CSR,FX build;
```

## Where the work is

**🟢 Native — configure, don't build**
- **Workflow** doctype = the whole approval state machine: states, role-gated transitions (Approve/Reject/Hold), self-approval block, `docstatus` mapping, per-state edit permissions, and field-updates/emails on a transition. Add a `review_comment` field and make it required on Reject via a transition **condition** — still config.
- **Notification** doctype = every "Notify / Send email to X": fire on `workflow_state` change (event = Value Change), recipients by role or doc field, Jinja templates, Email / Slack / System channel.
- Sales Order, Customer, Item (Service), Project, Payment Terms (Step 1); Sales Invoice from Timesheet/SO (Step 6).

**🟡 Exists in CX360 — reuse, just attach a Workflow**
- Resource Allocation (Step 3)
- Timesheet capacity/allocation rules via `timesheet_hooks.py` (Step 4)
- Cost Sheet report + Employee Rate Card (Step 5)

**🔴 Build — net-new code (the actual effort)**
- **New doctypes:** Project Budget (restore thin version, Step 2), Resource Requisition + Resource Change Request (Step 3), Month-End Billing Run (Step 4), Cost Sheet Request + materialised Cost Sheet snapshot (Step 5).
- **Transition side-effects** that native `update_field` can't do (they touch *other* documents): create a Resource Allocation when a Requisition is approved; update/release the RA on a Change Request; generate + snapshot the Cost Sheet on approval. Small per-step scripts (some could be Server Scripts).
- Setup: the 7 personas as **Frappe Roles**; a Workflow + the Notifications per reviewable doc (config).

See [`spec.md`](spec.md) for the per-step design and data model, and [`assumptions.md`](assumptions.md) for the native-capability check and open questions (notably **OQ-1**: who reviews the Sales Order — the map says Sales, an earlier call said Finance Manager).
