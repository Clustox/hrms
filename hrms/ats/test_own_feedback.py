# Copyright (c) 2026, Clustox and contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from hrms.ats.interviewer_access import own_feedback_only
from hrms.ats.roles import GUEST, RECRUITER
from hrms.ats.test_interviewer_access import make_user


class TestOwnFeedbackOnly(IntegrationTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def feedback_as(self, session_user, interviewer):
		frappe.set_user(session_user)
		own_feedback_only(frappe._dict(interviewer=interviewer))

	def test_a_guest_can_give_feedback_as_themselves(self):
		guest = make_user(GUEST)
		self.feedback_as(guest, guest)

	def test_a_guest_cannot_give_feedback_as_another_interviewer(self):
		guest, other = make_user(GUEST), make_user(GUEST)
		with self.assertRaises(frappe.PermissionError):
			self.feedback_as(guest, other)

	def test_an_employee_who_is_a_guest_is_held_to_the_same_rule(self):
		guest, other = make_user(GUEST, "Employee"), make_user(GUEST)
		with self.assertRaises(frappe.PermissionError):
			self.feedback_as(guest, other)

	def test_staff_may_write_feedback_for_an_interviewer(self):
		for role in (RECRUITER, "HR User", "HR Manager", "System Manager"):
			with self.subTest(role=role):
				staff, other = make_user(role), make_user(GUEST)
				self.feedback_as(staff, other)
