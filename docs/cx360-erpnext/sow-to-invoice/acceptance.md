# SOW to Invoice — Acceptance Criteria / Test Cases

**Siblings:** [`gap-analysis.md`](gap-analysis.md) · [`spec.md`](spec.md) · [`assumptions.md`](assumptions.md)
Consumed by `frappe-build` (writes the tests) and `frappe-quality` (runs them).

| # | Acceptance criterion | Test (Given / When / Then) | Seed data | Kind |
|---|---|---|---|---|
| AC-1 | A Sales Order can't be approved except by the reviewer role | **Given** an SO in Pending Review **When** a non-reviewer tries Approve **Then** blocked; **When** the reviewer approves **Then** state = Approved + DOE/FM notified | 1 Customer, 1 Item, 1 Project, 1 SO, a user per role | Acceptance (Playwright) |
| AC-2 | Rejecting requires a reason | **Given** a doc in Pending Review **When** reviewer rejects with empty `review_comment` **Then** blocked with "reason required" | any reviewable doc | Unit (`before_transition`) |
| AC-3 | Budget approval notifies the EM | **Given** a Project Budget in Pending Review **When** DOE approves **Then** state = Approved and the assigned EM gets the notification | 1 Project Budget (Pending), DOE + EM users | Acceptance |
| AC-4 | Approving a Resource Requisition creates/links a Resource Allocation | **Given** an approved Requisition for role R on project P **When** RM allocates employee E **Then** a Resource Allocation (E,P) exists and E + EM are notified | 1 Requisition, 1 employee, 1 project | Acceptance |
| AC-5 | Billable timesheet still needs an active allocation | **Given** employee E, no active RA on P for the month **When** a billable timesheet for E on P is submitted **Then** blocked ("no active Resource Allocation") | 1 employee, 1 project, 0 allocations, 1 timesheet (8h billable) | Unit (`test_timesheet_hooks.py`) |
| AC-6 | Approved Cost Sheet Request generates a snapshot and notifies | **Given** a Cost Sheet Request for Nov, approved by EM **When** generation runs **Then** a Cost Sheet doc with per-allocation rows exists and RM + EM are notified | 1 request, 1 employee w/ Rate Card, 1 allocation | Acceptance |
| AC-7 | Cost snapshot reconciles | **Given** employee E (monthly cost 100, 22 working days) allocated 50% to P **Then** the snapshot's E/P daily cost = 100/22 × 0.5 = 2.27 | E + Employee Rate Card (100/mo), 1 allocation 50% | Unit |
| AC-8 | Invoice approval notifies DOE | **Given** a Sales Invoice in Pending Review **When** DOE approves **Then** state = Approved and DOE is notified of the result | 1 Sales Invoice (Pending), DOE user | Acceptance |

**Seed data** reuses/extends `hrms/cx360/seed_sow_to_invoice.py` — keep it
idempotent; the test harness doesn't roll back between runs (see the environment
reference §3).

> AC-1's reviewer role depends on **OQ-1** (see [`assumptions.md`](assumptions.md)) —
> confirm Sales vs Finance Manager before this test is written.
