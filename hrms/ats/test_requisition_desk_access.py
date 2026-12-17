# Copyright (c) 2026, Clustox and contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from hrms.ats import permissions as perms
from hrms.ats.permissions import (
	is_portal_only,
	job_requisition_has_permission,
	job_requisition_query,
)


def make_user(*roles):
	email = f"rq.{frappe.generate_hash(length=8)}@example.com"
	return (
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": "Rq", "send_welcome_email": 0, "enabled": 1, "roles": [{"role": r} for r in roles]}
		)
		.insert(ignore_permissions=True)
		.name
	)


ATS_QUERIES = (
	perms.job_opening_query,
	perms.job_applicant_query,
	perms.candidate_query,
	perms.interview_query,
	perms.interview_feedback_query,
	perms.kanban_board_query,
	perms.job_requisition_query,
)
ATS_CHECKS = (
	perms.job_opening_has_permission,
	perms.job_applicant_has_permission,
	perms.candidate_has_permission,
	perms.interview_has_permission,
	perms.interview_feedback_has_permission,
	perms.kanban_board_has_permission,
	perms.job_requisition_has_permission,
)


class TestRequisitionDeskAccess(IntegrationTestCase):
	"""Managers and team leads raise requisitions in the employee portal and never in the desk."""

	def setUp(self):
		self.requester = make_user("Requisition Requester", "Team Lead")
		self.hr = make_user("HR Manager")
		self.addCleanup(frappe.form_dict.pop, "cmd", None)
		self.addCleanup(frappe.set_user, "Administrator")

	def from_desk(self):
		frappe.form_dict["cmd"] = "frappe.desk.reportview.get"

	def from_portal(self):
		frappe.form_dict["cmd"] = "frappe.client.get_list"

	def test_a_requester_is_blocked_in_the_desk(self):
		self.from_desk()
		self.assertTrue(is_portal_only(self.requester))
		self.assertEqual(job_requisition_query(self.requester), "1=0")
		self.assertFalse(job_requisition_has_permission(frappe._dict(name="X"), "read", self.requester))
		self.assertFalse(job_requisition_has_permission(frappe._dict(), "create", self.requester))

	def test_a_requester_is_not_blocked_in_the_portal(self):
		self.from_portal()
		self.assertEqual(job_requisition_query(self.requester), "")
		self.assertTrue(job_requisition_has_permission(frappe._dict(name="X"), "read", self.requester))

	def test_the_form_load_and_save_of_the_desk_are_blocked_too(self):
		for cmd in ("frappe.desk.form.load.getdoc", "frappe.desk.form.save.savedocs", "frappe.desk.search.search_link"):
			frappe.form_dict["cmd"] = cmd
			self.assertEqual(job_requisition_query(self.requester), "1=0", cmd)

	def test_calls_without_a_request_are_not_blocked(self):
		# the scheduler, e-mail rendering and workflows run without a desk call
		frappe.form_dict.pop("cmd", None)
		self.assertEqual(job_requisition_query(self.requester), "")

	def test_hr_still_works_in_the_desk(self):
		self.from_desk()
		self.assertFalse(is_portal_only(self.hr))
		self.assertEqual(job_requisition_query(self.hr), "")
		self.assertTrue(job_requisition_has_permission(frappe._dict(name="X"), "read", self.hr))

	def test_a_person_with_hr_and_requester_roles_is_not_blocked(self):
		both = make_user("Requisition Requester", "HR User")
		self.from_desk()
		self.assertFalse(is_portal_only(both))
		self.assertEqual(job_requisition_query(both), "")

	def test_the_administrator_is_never_blocked(self):
		self.from_desk()
		self.assertEqual(job_requisition_query("Administrator"), "")

	def test_the_desk_list_of_a_requester_is_empty_for_real(self):
		"""Through Frappe's own list call, not only the helper."""
		own = frappe.db.get_value("Job Requisition", {}, "name")
		if not own:
			self.skipTest("no requisition on this site")
		frappe.db.set_value("Job Requisition", own, "owner", self.requester)
		frappe.set_user(self.requester)
		self.from_portal()
		self.assertIn(own, frappe.get_list("Job Requisition", pluck="name"))
		self.from_desk()
		self.assertEqual(frappe.get_list("Job Requisition", pluck="name"), [])
		self.assertRaises(frappe.PermissionError, frappe.get_doc("Job Requisition", own).check_permission, "read")

	def test_interviewers_and_guests_see_no_ats_record_in_the_desk(self):
		self.from_desk()
		for roles in (("Interviewer",), ("ATS Guest",), ("Interviewer", "ATS Guest", "Requisition Requester")):
			user = make_user(*roles)
			for query in ATS_QUERIES:
				self.assertEqual(query(user), "1=0", f"{roles} {query.__name__}")
			for check in ATS_CHECKS:
				self.assertFalse(check(frappe._dict(name="X"), "read", user), f"{roles} {check.__name__}")

	def test_hr_staff_keep_the_ats_desk(self):
		self.from_desk()
		for role in ("HR User", "HR Manager", "ATS Recruiter", "System Manager"):
			user = make_user(role, "Interviewer")
			self.assertFalse(is_portal_only(user), role)
			self.assertNotEqual(perms.interview_query(user), "1=0", role)
			self.assertNotEqual(perms.job_applicant_query(user), "1=0", role)

	def test_the_guest_rules_still_apply_outside_the_desk(self):
		"""The portal and the code paths are unchanged: a guest without a share still sees nothing."""
		guest = make_user("ATS Guest")
		frappe.form_dict.pop("cmd", None)
		self.assertEqual(perms.job_opening_query(guest), "1=0")  # the existing guest rule, no shared jobs
