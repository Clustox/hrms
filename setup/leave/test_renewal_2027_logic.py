"""Unit tests for the pure 2027 leave-renewal logic (no Frappe required).

Run locally:  python -m pytest setup/leave/test_renewal_2027_logic.py -v
"""
import datetime as dt

try:  # module lives in the hrms package (hrms/renewal_2027_logic.py)
    from hrms.renewal_2027_logic import (
        annual_for_year,
        carry_forward_annual,
        classify,
        entitlements,
        round_half_up,
    )
except ModuleNotFoundError:  # fallback when run with the file's dir on sys.path
    from renewal_2027_logic import (
        annual_for_year,
        carry_forward_annual,
        classify,
        entitlements,
        round_half_up,
    )

YS = dt.date(2027, 1, 1)
YE = dt.date(2027, 12, 31)


def D(s):
    return dt.date.fromisoformat(s)


# --- round_half_up: must be half-UP, not banker's rounding -------------------
def test_round_half_up():
    assert round_half_up(7.5) == 8
    assert round_half_up(4.5) == 5          # banker's would give 4
    assert round_half_up(6.6667) == 7
    assert round_half_up(2.4) == 2
    assert round_half_up(10.0) == 10


# --- annual_for_year ---------------------------------------------------------
def test_annual_already_eligible_at_year_start():
    assert annual_for_year(D("2024-01-01"), YS, YE) == 10      # long tenure
    assert annual_for_year(D("2026-07-01"), YS, YE) == 10      # 6mo done exactly 2027-01-01


def test_annual_prorated_midyear():
    # joined 2026-10-01 -> 6mo on 2027-04-01 -> eligible Apr..Dec (9) -> 7.5 -> 8
    assert annual_for_year(D("2026-10-01"), YS, YE) == 8
    # joined 2026-11-01 -> 6mo on 2027-05-01 -> eligible May..Dec (8) -> 6.67 -> 7
    assert annual_for_year(D("2026-11-01"), YS, YE) == 7


def test_annual_not_eligible_this_year():
    # joined 2027-09-01 -> 6mo on 2028-03-01 > year end -> 0
    assert annual_for_year(D("2027-09-01"), YS, YE) == 0


# --- classify ----------------------------------------------------------------
def test_classify():
    assert classify(D("2026-11-15"), YS) == "probation"   # ~1.5mo
    assert classify(D("2026-12-01"), YS) == "probation"    # 1mo
    assert classify(D("2026-09-01"), YS) == "standard"     # 4mo
    assert classify(D("2020-01-01"), YS) == "standard"


def test_classify_probation_boundary():
    # < 3 whole months => probation; >= 3 => standard
    assert classify(D("2026-10-02"), YS) == "probation"    # just under 3mo
    assert classify(D("2026-10-01"), YS) == "standard"     # exactly 3mo


# --- entitlements ------------------------------------------------------------
def test_entitlements_probation():
    assert entitlements(D("2026-12-01"), YS, YE) == {"Sick Leave": 2}


def test_entitlements_band_3_6mo_no_annual():
    # joined 2026-10-01 is standard (3mo) but annual eligibility is 2027-04-01 ->
    # still gets prorated annual (8) because eligibility falls within the year.
    # Use a true 3-6mo-with-no-annual case: joined 2026-08-01 -> 6mo on 2027-02-01
    e = entitlements(D("2026-08-01"), YS, YE)
    assert e["Sick Leave"] == 7
    assert e["Casual Leave"] == 7
    # eligible Feb..Dec (11) -> 10*11/12 = 9.17 -> 9
    assert e["Annual Leave"] == 9


def test_entitlements_full_year():
    assert entitlements(D("2020-01-01"), YS, YE) == {
        "Sick Leave": 7, "Casual Leave": 7, "Annual Leave": 10,
    }


# --- carry_forward_annual ----------------------------------------------------
def test_carry_forward_caps_at_5():
    assert carry_forward_annual(0) == 0
    assert carry_forward_annual(3) == 3
    assert carry_forward_annual(5) == 5
    assert carry_forward_annual(8) == 5
    assert carry_forward_annual(-2) == 0
