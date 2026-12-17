# Copyright (c) 2026, Clustox and contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from hrms.ats.reschedule_request import request_reschedule
from hrms.ats.test_interviewer_access import make_interview, make_user
from hrms.ats.test_pipeline import make_job


class TestRescheduleRequest(IntegrationTestCase):
	def setUp(self):
		self.job = make_job("_Test Reschedule Request").insert()
		self.guest = make_user()
		self.stranger = make_user()
		self.interview = make_interview(self.job, [self.guest])

	def tearDown(self):
		frappe.set_user("Administrator")

	def comments(self):
		return frappe.get_all(
			"Comment", filters={"reference_doctype": "Interview", "reference_name": self.interview.name, "content": ["like", "%Reschedule requested%"]}, pluck="content"
		)

	def test_interviewer_can_ask_with_a_reason(self):
		frappe.set_user(self.guest)
		request_reschedule(self.interview.name, "Clash with a client call", "Thursday afternoon")
		frappe.set_user("Administrator")
		found = self.comments()
		self.assertEqual(len(found), 1)
		self.assertIn("Clash with a client call", found[0])
		self.assertIn("Thursday afternoon", found[0])

	def test_a_reason_is_required(self):
		frappe.set_user(self.guest)
		self.assertRaises(frappe.ValidationError, request_reschedule, self.interview.name, "   ")
		frappe.set_user("Administrator")
		self.assertFalse(self.comments())

	def test_only_an_interviewer_on_it_can_ask(self):
		frappe.set_user(self.stranger)
		self.assertRaises(frappe.PermissionError, request_reschedule, self.interview.name, "Busy")

	def test_a_finished_interview_cannot_be_rescheduled(self):
		self.interview.reload()
		self.interview.status = "Cleared"
		self.interview.save(ignore_permissions=True)
		frappe.set_user(self.guest)
		self.assertRaises((frappe.ValidationError, frappe.PermissionError), request_reschedule, self.interview.name, "Busy")

	def test_a_read_only_guest_cannot_move_the_interview_itself(self):
		frappe.set_user(self.guest)
		doc = frappe.get_doc("Interview", self.interview.name)
		self.assertRaises(
			frappe.PermissionError, doc.reschedule_interview, "2030-01-01", "09:00:00", "10:00:00"
		)
		frappe.set_user("Administrator")
		self.assertNotEqual(str(frappe.db.get_value("Interview", self.interview.name, "scheduled_on")), "2030-01-01")
