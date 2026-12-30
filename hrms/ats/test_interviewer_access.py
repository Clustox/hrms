# Copyright (c) 2026, Clustox and contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today

from hrms.ats.guest_access import active_grants, grant_access
from hrms.ats.permissions import is_restricted_guest
from hrms.ats.roles import GUEST
from hrms.ats.test_pipeline import make_job
from hrms.ats.test_stage_logic import new_applicant


def make_user(*roles):
	email = f"iv.{frappe.generate_hash(length=8)}@example.com"
	return frappe.get_doc(
		{"doctype": "User", "email": email, "first_name": "Iv", "send_welcome_email": 0, "enabled": 1, "roles": [{"role": r} for r in roles]}
	).insert(ignore_permissions=True).name


def make_interview(job, interviewers, offset=3):
	applicant = new_applicant(job, f"iv.{frappe.generate_hash(length=6)}@example.com")
	return frappe.get_doc(
		{
			"doctype": "Interview",
			"job_applicant": applicant.name,
			"job_opening": job.name,
			"designation": job.designation,
			"interview_type": frappe.get_all("Interview Type", pluck="name", limit=1)[0],
			"scheduled_on": add_days(today(), offset),
			"from_time": "11:00:00",
			"to_time": "12:00:00",
			"interview_details": [{"interviewer": u} for u in interviewers],
		}
	).insert(ignore_permissions=True)


def finish(interview, status="Cleared"):
	interview.reload()
	interview.status = status
	interview.save(ignore_permissions=True)


def grants(user, job):
	return active_grants(user, job.name)


def grant_row(user, job):
	return frappe.db.get_value(
		"Job Guest Access", {"user": user, "job_opening": job.name, "revoked_on": ["is", "not set"]}, ["auto_granted", "can_move_stages", "can_view_salary"], as_dict=True
	)


class TestInterviewerGetsAccess(IntegrationTestCase):
	def setUp(self):
		self.job = make_job("_Test Interviewer Access").insert()
		self.other_job = make_job("_Test Interviewer Other").insert()
		self.user = make_user()

	def test_assigning_an_interviewer_shares_the_job_with_no_extra_rights(self):
		make_interview(self.job, [self.user])
		row = grant_row(self.user, self.job)
		self.assertEqual((row.auto_granted, row.can_move_stages, row.can_view_salary), (1, 0, 0))
		self.assertIn(GUEST, frappe.get_roles(self.user))
		self.assertTrue(is_restricted_guest(self.user))

	def test_only_the_interviews_job_is_shared(self):
		make_interview(self.job, [self.user])
		self.assertFalse(grants(self.user, self.other_job))
		self.assertTrue(frappe.has_permission("Job Opening", "read", self.job.name, user=self.user))
		self.assertFalse(frappe.has_permission("Job Opening", "read", self.other_job.name, user=self.user))

	def test_hr_staff_do_not_get_a_grant(self):
		for role in ("ATS Recruiter", "HR User", "HR Manager", "System Manager"):
			with self.subTest(role=role):
				staff = make_user(role)
				make_interview(self.job, [staff])
				self.assertFalse(grants(staff, self.job))

	def test_access_ends_with_the_last_open_interview(self):
		first = make_interview(self.job, [self.user])
		second = make_interview(self.job, [self.user], offset=4)
		finish(first)
		self.assertTrue(grants(self.user, self.job))  # one interview is still open
		finish(second, "Rejected")
		self.assertFalse(grants(self.user, self.job))
		self.assertNotIn(GUEST, frappe.get_roles(self.user))

	def test_a_cancelled_interview_ends_the_access(self):
		interview = make_interview(self.job, [self.user])
		finish(interview, "Cancelled")
		self.assertFalse(grants(self.user, self.job))

	def test_removing_the_interviewer_ends_the_access(self):
		interview = make_interview(self.job, [self.user, make_user()])
		interview.reload()
		interview.set("interview_details", [d for d in interview.interview_details if d.interviewer != self.user])
		interview.save(ignore_permissions=True)
		self.assertFalse(grants(self.user, self.job))

	def test_deleting_the_interview_ends_the_access(self):
		interview = make_interview(self.job, [self.user])
		frappe.delete_doc("Interview", interview.name, force=1, ignore_permissions=True)
		self.assertFalse(grants(self.user, self.job))

	def test_access_an_administrator_gave_by_hand_is_never_removed(self):
		grant_access(self.user, self.job.name, can_view_salary=1)
		interview = make_interview(self.job, [self.user])
		self.assertEqual(grant_row(self.user, self.job).auto_granted, 0)
		finish(interview)
		row = grant_row(self.user, self.job)
		self.assertIsNotNone(row)
		self.assertEqual(row.can_view_salary, 1)

	def test_a_returning_interviewer_gets_the_access_back_without_the_old_extras(self):
		grant_access(self.user, self.job.name, can_move_stages=1)
		frappe.db.set_value("Job Guest Access", {"user": self.user, "job_opening": self.job.name}, "revoked_on", frappe.utils.now_datetime())
		make_interview(self.job, [self.user])
		row = grant_row(self.user, self.job)
		self.assertEqual((row.auto_granted, row.can_move_stages), (1, 0))
