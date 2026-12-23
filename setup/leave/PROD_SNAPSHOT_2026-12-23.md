# Prod snapshot — before 2027 leave renewal (non-Annual run)

Captured 2026-12-23, site hrms.localhost (AWS, docker-frappe-1).

## State before any write
- `HR Settings.send_leave_notification` = **1** (restore to this after)
- Total submitted Leave Allocations (`docstatus=1`) = **698**
- Active employees = 112 (107 standard, 5 probation)

## Leave Type settings BEFORE Phase 1
| Type | max | applicable_after | is_carry_forward | maxcf |
|---|---|---|---|---|
| Annual | 10 | 182 | 1 | 5 |
| Casual | 5 | 0 | 0 | 0 |
| Marriage | 5 | 0 | 0 | 0 |
| Maternity | 30 | 182 | 0 | 0 |
| Sick | 7 | 0 | 0 | 0 |

## Allocations overlapping the 2027 window BEFORE run (conflicts the renewal will skip)
Relevant to renewal (Annual/Sick/Casual only):
- Annual: CT-00343 HR-LAL-2026-00840 (2026-10-29 → 2027-12-31)  ← FIXED to 2026-12-31
- Sick (benign, probation): CT-00378 HR-LAL-2026-00836 (→2027-01-19), CT-00381 HR-LAL-2026-00859 (→2027-03-02), CT-00382 HR-LAL-2026-00861 (→2027-03-07)

Not relevant to renewal (different leave types, left untouched): 127 Religious (→2028-12-31),
3 Bereavement, 3 Compensatory.

## CT-00343 Annual detail (before fix)
- HR-LAL-2026-00061: 2026-01-01→2026-12-31, new 10, docstatus=2 (CANCELLED)
- HR-LAL-2026-00841: 2026-10-01→2026-10-28, new 5, docstatus=1 (expired, net 0)
- HR-LAL-2026-00840: 2026-10-29→2027-12-31, new 5, docstatus=1  ← to_date corrected to 2026-12-31
- Net Annual balance = 0 (manual Leave Adjustment HR-LAD-2026-00001 −5). Unchanged by the fix.

## Expected after non-Annual live run
- created = 216 (107 Sick + 107 Casual + 2 probation Sick); skipped(overlap) = 3; failed = 0
- Annual deferred to Jan-1 scheduled job (would create 107 after CT-00343 fix).

---

## WHAT WAS ACTUALLY DONE (2026-12-23, live on prod)

1. **Leave Type caps** (hrms.renewal_2027.run): Annual max 10→15, Casual 5→7,
   Marriage 5→3, Maternity 30→84 & after 182→365. Sick unchanged (7).
2. **Leave Policy** "Clustox Leave Policy 2027" created+submitted = HR-LPOL-2026-00002.
3. **Leave Period boundaries corrected** (hrms.fix_period_2027.run) — REVERSIBLE:
   - HR-LPR-2026-00001 to_date 2027-01-31 → **2026-12-31**  (undo: set back to 2027-01-31)
   - created HR-LPR-2026-00002 = 2027-01-01 → 2027-12-31  (undo: delete it)
   - Reason: the 2026 period reaching into Jan-2027 made Frappe's max-allocation
     check stack 2027 onto 2026 (7+7 > max 7), failing 211 allocations.
4. **Non-Annual allocations** (Sick + Casual) created for 2027: 216 total
   (Casual 107 = 749 days; Sick 109 = 753 days). failed=0. 8 benign/idempotent skips.
5. **CT-00343** (hrms.fix_ct00343.run) — REVERSIBLE: HR-LAL-2026-00840 to_date
   2027-12-31 → 2026-12-31 (allocation + its 2027-dated ledger rows). Balance
   unchanged (0). Undo: set those to_dates back to 2027-12-31.

Email safety: send_leave_notification stayed/restored to 1; ZERO Leave Allocation
emails queued during the run (mute worked).

## Jan-1 Annual job — ARMED
- Scheduled Job Type `h8bn2vhb9i`, method `hrms.renewal_2027.scheduled_run`,
  Cron `0 1 1 1 *` (01:00 on 1 Jan, Asia/Karachi), create_log=1, stopped=0.
- scheduled_run is Annual-only, date-guarded (no-op before 2027) and idempotent.
- Verified today: running it now prints "before 2027 — skipping".
- Jan-1 check: Scheduled Job Log for the job + Error Log title "renewal_2027_scheduled"
  (logs the created/skipped/failed summary). Expected: 107 Annual allocations.
- After it runs cleanly, delete the Scheduled Job Type (or set stopped=1).

## Source control
- Committed on branch `feat/leave-renewal-2027`; PR Clustox/hrms#95 -> develop.
- Module lives at hrms/renewal_2027.py + hrms/renewal_2027_logic.py (importable).
- Prod apps/hrms is a live `develop` checkout with its own uncommitted hot-edits;
  renewal files are present there (persistent) and were NOT git-committed on prod.
  Merge #95 before any clean prod redeploy so the files survive one.

## STILL OPEN
- **CT-00343 cancelled original** (HR-LAL-2026-00061, the real 2026 Annual 10) — HR
  to decide whether it should be restored; his current Annual balance is 0.
