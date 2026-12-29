"""Tests for recomputing Attendance after a missed-punch is approved.

A missed-punch (Attendance Request with custom_is_punch_request) is usually
filed for a day already marked Absent. Approving it creates the checkin but, in
the original code, left the Absent row untouched -- so the day stayed Absent at
0h despite a full punch pair. reconcile_attendance_from_checkins fixes that.
"""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import get_datetime
from unittest.mock import patch, MagicMock

from hrms.overrides import attendance_request as ar


def _log(t, lt):
	return frappe._dict(name=f"CK-{t}", employee="EMP-1", log_type=lt, time=get_datetime(t))


def _shift(absent_th=0, half_th=0):
	return frappe._dict(
		determine_check_in_and_check_out="Alternating entries as IN and OUT during the same shift",
		working_hours_calculation_based_on="First Check-in and Last Check-out",
		working_hours_threshold_for_absent=absent_th,
		working_hours_threshold_for_half_day=half_th,
	)


class TestStatusFromLogs(FrappeTestCase):
	def test_full_day_with_zero_thresholds_is_present(self):
		logs = [_log("2026-12-01 14:00:00", "IN"), _log("2026-12-01 23:00:00", "OUT")]
		with patch.object(ar.frappe.db, "get_value", return_value=_shift()):
			status, hours, in_t, out_t = ar._status_from_logs(logs, "QC")
		self.assertEqual(status, "Present")
		self.assertEqual(hours, 9.0)
		self.assertEqual(in_t, get_datetime("2026-12-01 14:00:00"))
		self.assertEqual(out_t, get_datetime("2026-12-01 23:00:00"))

	def test_below_absent_threshold_stays_absent(self):
		logs = [_log("2026-12-01 14:00:00", "IN"), _log("2026-12-01 14:30:00", "OUT")]  # 0.5h
		with patch.object(ar.frappe.db, "get_value", return_value=_shift(absent_th=4, half_th=7)):
			status, *_ = ar._status_from_logs(logs, "QC")
		self.assertEqual(status, "Absent")

	def test_between_thresholds_is_half_day(self):
		logs = [_log("2026-12-01 14:00:00", "IN"), _log("2026-12-01 19:00:00", "OUT")]  # 5h
		with patch.object(ar.frappe.db, "get_value", return_value=_shift(absent_th=4, half_th=7)):
			status, *_ = ar._status_from_logs(logs, "QC")
		self.assertEqual(status, "Half Day")


class TestReconcileAttendance(FrappeTestCase):
	def test_skips_a_protected_status(self):
		# On Leave / WFH / On Duty must never be overwritten by a punch
		with patch.object(
			ar.frappe.db, "get_value", return_value=frappe._dict(name="ATT-1", status="On Leave", shift="QC")
		), patch.object(ar, "_day_checkins") as m_logs:
			res = ar.reconcile_attendance_from_checkins("EMP-1", "2026-12-01")
		self.assertIsNone(res)
		m_logs.assert_not_called()

	def test_skips_when_no_attendance_row_exists(self):
		with patch.object(ar.frappe.db, "get_value", return_value=None), patch.object(
			ar, "_day_checkins"
		) as m_logs:
			res = ar.reconcile_attendance_from_checkins("EMP-1", "2026-12-01")
		self.assertIsNone(res)
		m_logs.assert_not_called()

	def test_recomputes_absent_to_present_and_relinks_checkins(self):
		existing = frappe._dict(name="ATT-1", status="Absent", shift="QC")
		logs = [_log("2026-12-01 14:00:00", "IN"), _log("2026-12-01 23:00:00", "OUT")]
		att_doc = MagicMock()
		from hrms.hr.doctype.employee_checkin import employee_checkin as eci

		with patch.object(ar.frappe.db, "get_value", side_effect=[existing, _shift()]), patch.object(
			ar, "_day_checkins", return_value=logs
		), patch.object(ar.frappe, "get_doc", return_value=att_doc), patch.object(
			ar.frappe, "delete_doc"
		) as m_del, patch.object(eci, "mark_attendance_and_link_log") as m_mark:
			res = ar.reconcile_attendance_from_checkins("EMP-1", "2026-12-01")

		self.assertEqual(res, "Present")
		att_doc.cancel.assert_called_once()  # stale Absent cancelled
		m_del.assert_called_once()  # ...and deleted
		m_mark.assert_called_once()  # fresh attendance created + checkins linked
		args, kwargs = m_mark.call_args
		self.assertEqual(args[0], logs)  # linked the day's checkins
		self.assertEqual(args[1], "Present")  # with the recomputed status
