# Copyright (c) 2026, Clustox and contributors
# See license.txt
"""Scheduling an interview: a candidate has at most one open interview of a type; it is moved, not booked again."""

import frappe
from frappe.tests import IntegrationTestCase

from hrms.ats.test_pipeline import make_job
from hrms.ats.test_stage_log import make_applicant
from hrms.hr.doctype.job_applicant.job_applicant import (
	get_open_interviews,
	reschedule_interview,
	schedule_interview,
)


def make_type(name: str) -> str:
	if not frappe.db.exists("Interview Type", name):
		if not frappe.db.exists("Skill", "_Test Sched Skill"):
			frappe.get_doc({"doctype": "Skill", "skill_name": "_Test Sched Skill"}).insert()
		frappe.get_doc(
			{
				"doctype": "Interview Type",
				"interview_type_name": name,
				"expected_skill_set": [{"skill": "_Test Sched Skill"}],
			}
		).insert()
	return name


def book(applicant, interview_type, on="2026-12-30", start="14:30:00", end="15:30:00"):
	return schedule_interview(
		applicant.name, interview_type, on, start, end, [], "Onsite", "Meeting room 1"
	)


class TestInterviewScheduling(IntegrationTestCase):
	def setUp(self):
		self.first = make_type("_Test Sched First Round")
		self.second = make_type("_Test Sched Second Round")
		job = make_job("_Test Job Sched").insert()
		self.applicant = make_applicant(job, "sched.test@example.com")

	def test_a_second_open_interview_of_the_same_type_is_refused(self):
		first = book(self.applicant, self.first)
		with self.assertRaises(frappe.ValidationError) as caught:
			book(self.applicant, self.first, on="2026-12-31")
		self.assertIn(first, str(caught.exception))
		self.assertEqual(len(get_open_interviews(self.applicant.name, self.first)), 1)

	def test_a_different_type_can_be_scheduled(self):
		book(self.applicant, self.first)
		book(self.applicant, self.second)
		self.assertEqual(len(get_open_interviews(self.applicant.name)), 2)

	def test_a_finished_or_cancelled_interview_does_not_block_a_new_one(self):
		first = book(self.applicant, self.first)
		frappe.db.set_value("Interview", first, "status", "Cleared")
		book(self.applicant, self.first, on="2026-12-31")  # a re-take after the first one was cleared

		other = book(self.applicant, self.second)
		frappe.db.set_value("Interview", other, "status", "Cancelled")
		book(self.applicant, self.second)  # the cancelled one does not block

	def test_open_interviews_come_with_time_and_status(self):
		name = book(self.applicant, self.first)
		(row,) = get_open_interviews(self.applicant.name)
		self.assertEqual((row.name, row.interview_type, row.status), (name, self.first, "Pending"))

	def test_rescheduling_moves_the_interview_and_books_no_second_one(self):
		name = book(self.applicant, self.first)
		reschedule_interview(name, "2026-12-31", "10:00:00", "11:00:00")
		self.assertEqual(str(frappe.db.get_value("Interview", name, "scheduled_on")), "2026-12-31")
		self.assertEqual(len(get_open_interviews(self.applicant.name, self.first)), 1)

	def test_a_finished_interview_cannot_be_rescheduled(self):
		name = book(self.applicant, self.first)
		frappe.db.set_value("Interview", name, "status", "Cleared")
		self.assertRaises(frappe.ValidationError, reschedule_interview, name, "2026-12-31", "10:00:00", "11:00:00")
