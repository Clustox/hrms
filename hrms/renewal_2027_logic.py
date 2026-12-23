"""Pure 2027 leave-renewal logic — no Frappe, no DB (so it is unit-testable).

The Frappe applier (`renewal_2027.py`) imports these functions and wraps them
in Leave Allocation creation. Rules are HR-confirmed (see the understanding doc):

  * Annual eligibility = 6 months of service from joining date, rolling.
  * Annual proration (first eligible year) = round_half_up(10 * eligible_months / 12),
    eligible_months counted from the month they complete 6 months through December;
    already-eligible at year start -> full 10; not eligible until after year end -> 0.
    No floor/cap on the prorated value.
  * Probation (< 3 months) -> Sick 2 only.
  * Standard -> Sick 7 + Casual 7, plus Annual when eligible this year.
  * Annual carry-forward capped at 5.
"""
import calendar
import datetime as dt
from decimal import ROUND_HALF_UP, Decimal

PROBATION_MONTHS = 3
ELIGIBILITY_MONTHS = 6
ANNUAL_BASE = 10
CF_CAP = 5


def round_half_up(x) -> int:
    """Round half away from zero (Python's round() is banker's — 4.5 -> 4)."""
    return int(Decimal(str(x)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def add_months(d: dt.date, n: int) -> dt.date:
    m = d.month - 1 + n
    y = d.year + m // 12
    m = m % 12 + 1
    day = min(d.day, calendar.monthrange(y, m)[1])
    return dt.date(y, m, day)


def whole_months_between(start: dt.date, end: dt.date) -> int:
    """Whole calendar months from `start` to `end` (negative if end < start)."""
    months = (end.year - start.year) * 12 + (end.month - start.month)
    if end.day < start.day:
        months -= 1
    return months


def classify(doj: dt.date, year_start: dt.date) -> str:
    return "probation" if whole_months_between(doj, year_start) < PROBATION_MONTHS else "standard"


def annual_for_year(doj: dt.date, year_start: dt.date, year_end: dt.date, base: int = ANNUAL_BASE) -> int:
    elig = add_months(doj, ELIGIBILITY_MONTHS)
    if elig > year_end:
        return 0
    if elig <= year_start:
        return base
    eligible_months = (year_end.year - elig.year) * 12 + (year_end.month - elig.month) + 1
    return round_half_up(base * eligible_months / 12)


def carry_forward_annual(remaining, cap: int = CF_CAP) -> float:
    return min(cap, max(0, remaining))


def entitlements(doj: dt.date, year_start: dt.date, year_end: dt.date) -> dict:
    """New-allocation quotas for 2027 (Annual carry-forward added by the applier)."""
    if classify(doj, year_start) == "probation":
        return {"Sick Leave": 2}
    e = {"Sick Leave": 7, "Casual Leave": 7}
    annual = annual_for_year(doj, year_start, year_end)
    if annual > 0:
        e["Annual Leave"] = annual
    return e
