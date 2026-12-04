import unittest

from hrms.api import _no_log_day


# _no_log_day decides the status of a day that has NO check-in row: holiday / absent /
# leave / a submitted Attendance status / skip. Pure (no DB), so these pin the exact rules
# the timesheet now follows (holidays shown as "Holiday", past working no-log days as "Absent").
class TestNoLogDay(unittest.TestCase):
	def test_public_holiday_shows_holiday(self):
		# 27 Nov: a public holiday (weekly_off=False) in the past -> a "Holiday" row.
		self.assertEqual(_no_log_day(None, False, False, True, False, True), "Holiday")

	def test_weekly_off_is_hidden(self):
		# Weekends (weekly_off=True) stay hidden, as they were before.
		self.assertIsNone(_no_log_day(None, False, True, True, False, True))

	def test_past_working_day_with_no_logs_is_absent(self):
		self.assertEqual(_no_log_day(None, False, None, True, False, True), "Absent")

	def test_today_with_no_logs_is_not_absent_yet(self):
		self.assertIsNone(_no_log_day(None, False, None, False, True, True))

	def test_future_working_day_is_skipped(self):
		self.assertIsNone(_no_log_day(None, False, None, False, False, True))

	def test_approved_leave_shows_on_leave(self):
		self.assertEqual(_no_log_day(None, True, None, True, False, True), "On Leave")

	def test_attendance_status_wins_over_absent_fallback(self):
		# A submitted Attendance record (e.g. Half Day) is authoritative over the Absent fallback.
		self.assertEqual(_no_log_day("Half Day", False, None, True, False, True), "Half Day")

	def test_attendance_status_wins_over_bare_leave(self):
		self.assertEqual(_no_log_day("Half Day", True, None, True, False, True), "Half Day")

	def test_holiday_beats_attendance_and_leave(self):
		# A public holiday is a holiday even if a stray Attendance/leave overlaps it.
		self.assertEqual(_no_log_day("Absent", True, False, True, False, True), "Holiday")

	def test_before_joining_is_skipped(self):
		self.assertIsNone(_no_log_day(None, False, False, True, False, False))
