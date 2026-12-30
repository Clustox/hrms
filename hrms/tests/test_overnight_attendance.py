# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# See license.txt

from frappe.utils import add_days, get_datetime, getdate

import frappe
from erpnext.setup.doctype.employee.test_employee import make_employee

from hrms.hr.doctype.employee_checkin.test_employee_checkin import make_checkin
from hrms.hr.doctype.shift_type.test_shift_type import make_shift_assignment, setup_shift_type
from hrms.overnight_attendance import relink_and_reconcile
from hrms.tests.utils import HRMSTestSuite


class TestOvernightAttendance(HRMSTestSuite):
	"""Reconcile of overnight sessions whose FIRST punch is off-shift.

	An employee who arrives before the shift's check-in window has a first
	punch stored off-shift (``shift`` unset). Their genuine post-midnight
	check-out is a separate shift lookup and can be mis-tagged to the next
	day. The reconcile must still group the whole session and re-attribute
	the late punch to the correct day -- it must not skip the session just
	because its first punch carries no shift.
	"""

	def setUp(self):
		# QC-style overnight shift: 14:00 -> 23:00.
		self.shift = setup_shift_type(
			shift_type="_Test Overnight QC",
			start_time="14:00:00",
			end_time="23:00:00",
			working_hours_threshold_for_absent=0,
			working_hours_threshold_for_half_day=0,
		)
		self.employee = make_employee("overnight_qc@example.com", company="_Test Company")

		self.day = add_days(getdate(), -10)
		self.next_day = add_days(self.day, 1)
		frappe.db.set_value("Employee", self.employee, "date_of_joining", add_days(self.day, -30))
		make_shift_assignment(self.shift.name, self.employee, self.day)

	def _punch(self, time, log_type, shift=None, shift_start=None, shift_end=None, offshift=0):
		"""Create a check-in and force its stored shift attribution, bypassing
		``fetch_shift`` so we can reproduce the mis-tagged on-disk state."""
		log = make_checkin(self.employee, time=time, latitude=31.5, longitude=74.3, log_type=log_type)
		frappe.db.set_value(
			"Employee Checkin",
			log.name,
			{"shift": shift, "shift_start": shift_start, "shift_end": shift_end, "offshift": offshift},
			update_modified=False,
		)
		return log.name

	def _build_session(self):
		d, d1 = self.day, self.next_day
		# Off-shift early arrival (before the check-in window) -> shift unset.
		c_in = self._punch(f"{d} 11:21:00", "IN", offshift=1)
		# On-shift evening check-out, tagged to the correct day.
		c_out = self._punch(
			f"{d} 23:22:00", "OUT", self.shift.name, f"{d} 14:00:00", f"{d} 23:00:00", 0
		)
		# Genuine post-midnight check-out, MIS-TAGGED to the next day's shift.
		c_pm = self._punch(
			f"{d1} 00:20:00", "OUT", self.shift.name, f"{d1} 14:00:00", f"{d1} 23:00:00", 0
		)
		return c_in, c_out, c_pm

	def test_offshift_first_punch_session_is_relinked_not_skipped(self):
		c_in, c_out, c_pm = self._build_session()

		relink_and_reconcile(self.day)

		# The post-midnight punch is re-attributed to the real shift day...
		self.assertEqual(
			frappe.db.get_value("Employee Checkin", c_pm, "shift_start"),
			get_datetime(f"{self.day} 14:00:00"),
		)
		# ...and the off-shift early arrival is pulled onto the shift.
		self.assertEqual(frappe.db.get_value("Employee Checkin", c_in, "offshift"), 0)
		self.assertEqual(frappe.db.get_value("Employee Checkin", c_in, "shift"), self.shift.name)

	def test_post_midnight_checkout_corrects_attendance_day(self):
		c_in, c_out, c_pm = self._build_session()

		# The day's Attendance was computed WITHOUT the post-midnight punch:
		# check-out looks like 23:22, ~12h. It is linked to the on-shift punch.
		attendance = frappe.get_doc(
			{
				"doctype": "Attendance",
				"employee": self.employee,
				"company": "_Test Company",
				"attendance_date": self.day,
				"status": "Present",
				"shift": self.shift.name,
				"in_time": f"{self.day} 11:21:00",
				"out_time": f"{self.day} 23:22:00",
				"working_hours": 12.0,
			}
		).insert()
		attendance.submit()
		frappe.db.set_value("Employee Checkin", c_out, "attendance", attendance.name, update_modified=False)

		relink_and_reconcile(self.day)

		attendance.reload()
		# Still the same day -- not pushed to the next day.
		self.assertEqual(getdate(attendance.attendance_date), getdate(self.day))
		# Check-out now reflects the real post-midnight punch.
		self.assertEqual(attendance.out_time, get_datetime(f"{self.next_day} 00:20:00"))
		self.assertGreater(attendance.working_hours, 12.0)
