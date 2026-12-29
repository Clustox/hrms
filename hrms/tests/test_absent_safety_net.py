import unittest
from datetime import datetime

from hrms.absent_safety_net import work_session


def _dt(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")


class TestWorkSession(unittest.TestCase):
    """work_session(times) decides, from a day's check-ins, whether the person was
    present and the in/out/hours to record. A day with ANY genuine check-in must be
    presentable (so it never stays Absent). Clustox has no overnight shifts, so a punch
    before 06:00 is a prior-day spillover (an overnight check-out), not a presence
    signal on its own."""

    def test_no_checkins_is_not_present(self):
        self.assertIsNone(work_session([]))

    def test_simple_in_out_day(self):
        s = work_session([_dt("2026-12-09 12:04:22"), _dt("2026-12-09 21:21:00")])
        self.assertEqual(s[0], _dt("2026-12-09 12:04:22"))
        self.assertEqual(s[1], _dt("2026-12-09 21:21:00"))
        self.assertEqual(s[2], 9.28)

    def test_leading_post_midnight_spillover_is_dropped(self):
        # 00:09 is the previous day's overnight check-out; the session is 12:04..21:21
        s = work_session([_dt("2026-12-09 00:09:55"), _dt("2026-12-09 12:04:22"), _dt("2026-12-09 21:21:00")])
        self.assertEqual(s[0], _dt("2026-12-09 12:04:22"))
        self.assertEqual(s[1], _dt("2026-12-09 21:21:00"))
        self.assertEqual(s[2], 9.28)

    def test_lone_post_midnight_punch_is_not_presence(self):
        self.assertIsNone(work_session([_dt("2026-12-09 02:21:34")]))
        self.assertIsNone(work_session([_dt("2026-12-09 00:09:00"), _dt("2026-12-09 03:00:00")]))

    def test_lone_daytime_punch_is_present_zero_hours(self):
        s = work_session([_dt("2026-12-09 13:00:00")])
        self.assertEqual(s[0], _dt("2026-12-09 13:00:00"))
        self.assertIsNone(s[1])
        self.assertEqual(s[2], 0.0)

    def test_hours_capped_at_18(self):
        s = work_session([_dt("2026-12-09 06:00:00"), _dt("2026-12-10 00:00:00")])  # 18h exactly
        self.assertEqual(s[2], 18.0)

    def test_order_independent(self):
        s = work_session([_dt("2026-12-09 21:21:00"), _dt("2026-12-09 12:04:22")])
        self.assertEqual(s[0], _dt("2026-12-09 12:04:22"))
        self.assertEqual(s[2], 9.28)


def run():
    res = unittest.TextTestRunner(verbosity=1).run(
        unittest.TestLoader().loadTestsFromTestCase(TestWorkSession)
    )
    out = [f"RESULT failures={len(res.failures)} errors={len(res.errors)} ran={res.testsRun}"]
    for t, e in list(res.errors) + list(res.failures):
        out.append(f"--- {t._testMethodName}\n{e[-700:]}")
    return "\n".join(out)
