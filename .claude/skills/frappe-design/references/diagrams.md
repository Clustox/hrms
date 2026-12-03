# Which diagram for which story shape

Pick the diagram that shows the mechanism the story is actually about. One good
diagram per step beats five generic ones.

| The story is about… | Use | Why |
|---|---|---|
| A multi-role handoff over time (A submits → B reviews → system notifies) | `sequenceDiagram` | Shows order and who acts when |
| A document moving through approval states | `stateDiagram-v2` | Shows the state machine and the role-gated transitions |
| Data/control flowing between systems or steps | `flowchart LR` / `TD` | Shows the pipeline and branch points |
| The shape of new/changed doctypes and their links | `erDiagram` | Shows fields and relationships the builder creates |

## Mermaid patterns we use

**Gap-analysis diagram — native vs. build, colored.** This is the one diagram
`gap-analysis.md` carries, and the one the manager looks at. Group every node
into three `subgraph`s and **color them** so a reader sees what's reused vs. net-
new without reading a word. Flow edges show how the pieces connect; dashed
`governs` edges show the new workflow layer wrapping existing docs.

```mermaid
flowchart LR
  subgraph New["🔴 This design adds (build)"]
    WF[Workflow + Notification layer]
    REQ[New request doctypes]
  end
  subgraph CX["🟡 CX360 (built — reuse)"]
    RA[Resource Allocation]
    ERC[Employee Rate Card]
  end
  subgraph Stock["🟢 Stock ERPNext (native — configure)"]
    SO[Sales Order]
    TS[Timesheet]
  end
  SO --> REQ --> RA --> TS
  WF -. governs .-> SO
  classDef native fill:#d8f0dd,stroke:#5aa06a,color:#12331c;
  classDef built  fill:#fdecc8,stroke:#e0a23c,color:#3a2a08;
  classDef build  fill:#f7d6d6,stroke:#cf5b5b,color:#3a0f0f;
  class SO,TS native;
  class RA,ERC built;
  class WF,REQ build;
```

Keep the colors consistent everywhere (green = native, amber = built, red =
build). The fills are light with dark text, so they stay legible in both light
and dark render themes. `spec.md`'s §1 architecture baseline can reuse this same
diagram or a fuller version of it.

**Approval state machine** — the standard CX360 review loop:

```mermaid
stateDiagram-v2
  [*] --> Draft
  Draft --> Pending_Review: Submit (initiator)
  Pending_Review --> Approved: Approve (reviewer role)
  Pending_Review --> Rejected: Reject (reviewer role)
  Pending_Review --> On_Hold: Hold (reviewer role)
  On_Hold --> Pending_Review: Resume
  Rejected --> Draft: Revise
  Approved --> [*]
```

**Role handoff** — a sequence per step:

```mermaid
sequenceDiagram
  actor EM as Engineering Manager
  actor FM as Finance Manager
  participant Sys as System
  EM->>Sys: Submit budget for review
  Sys->>FM: Notify "budget pending"
  FM->>Sys: Approve
  Sys->>EM: Notify "budget approved"
```

## Rendering to HTML

If you render the design to an HTML artifact, mermaid blocks usually render
natively. If a specific diagram shows as raw text, convert just that one to
inline SVG (keep it theme-aware: don't hard-code colors that vanish in dark
mode). Keep the markdown with its mermaid source as the authoritative version.
