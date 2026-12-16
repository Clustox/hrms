# Copyright (c) 2026, Clustox and contributors
# See license.txt
"""The interviewer's portal tab: an interviewer sees and acts on their own interviews, and only those."""

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today

from hrms.ats import interviewer_portal as portal
from hrms.ats.test_interview_scheduling import make_type
from hrms.ats.test_pipeline import make_job
from hrms.ats.test_stage_log import make_applicant
from hrms.hr.doctype.job_applicant.job_applicant import schedule_interview


def make_user(email: str) -> str:
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": "Portal", "send_welcome_email": 0, "roles": [{"role": "Interviewer"}]}
		).insert(ignore_permissions=True)
	return email


class TestInterviewerPortal(IntegrationTestCase):
	def setUp(self):
		tag = frappe.generate_hash(length=6)  # fresh people each run: an earlier run's interviews must not show up
		self.me = make_user(f"portal.me.{tag}@example.com")
		self.other = make_user(f"portal.other.{tag}@example.com")
		self.type = make_type("_Test Portal Round")
		job = make_job("_Test Job Portal").insert()
		self.applicant = make_applicant(job, f"portal.candidate.{tag}@example.com")
		self.today_interview = self.book(today(), [self.me])
		self.later_interview = self.book(add_days(today(), 5), [self.me], interview_type=make_type("_Test Portal Round Two"))
		self.not_mine = self.book(today(), [self.other], interview_type=make_type("_Test Portal Round Three"))

	def tearDown(self):
		frappe.set_user("Administrator")

	def book(self, on, interviewers, interview_type=None):
		return schedule_interview(
			self.applicant.name,
			interview_type or self.type,
			on,
			"09:00:00",
			"10:00:00",
			[{"interviewer": u} for u in interviewers],
			"Onsite",
			"Room 1",
		)

	def as_me(self):
		frappe.set_user(self.me)

	def test_the_tab_shows_only_to_an_interviewer(self):
		self.as_me()
		self.assertTrue(portal.is_interviewer())
		frappe.set_user(make_user(f"portal.nobody.{frappe.generate_hash(length=6)}@example.com"))
		self.assertFalse(portal.is_interviewer())

	def test_the_list_holds_only_my_interviews(self):
		self.as_me()
		names = {r["name"] for r in portal.get_my_interviews()["upcoming"]}
		self.assertEqual(names, {self.today_interview, self.later_interview})

	def test_another_interviewers_interview_cannot_be_opened(self):
		self.as_me()
		self.assertRaises(frappe.PermissionError, portal.get_my_interview, self.not_mine)
		self.assertRaises(frappe.PermissionError, portal.submit_feedback, self.not_mine, "Recommend", "x", [])
		self.assertRaises(frappe.PermissionError, portal.request_another_time, self.not_mine, "busy")

	def test_the_detail_has_the_resume_and_the_skills_to_rate(self):
		frappe.db.set_value("Job Applicant", self.applicant.name, "resume_attachment", "/private/files/cv_portal.txt")
		frappe.db.set_value("Interview", self.today_interview, "resume_link", None)
		self.as_me()
		data = portal.get_my_interview(self.today_interview)
		# an uploaded CV is opened through download_resume, which checks the interviewer
		self.assertIn("download_resume", data["resume_url"])
		self.assertEqual(data["skills"], ["_Test Sched Skill"])
		self.assertTrue(data["can_give_feedback"])
		self.assertNotIn("salary", " ".join(data.keys()).lower())

	def test_feedback_cannot_be_given_before_the_interview_day(self):
		self.as_me()
		self.assertFalse(portal.get_my_interview(self.later_interview)["can_give_feedback"])

	def test_feedback_is_submitted_once_with_a_rating_per_skill(self):
		self.as_me()
		self.assertRaises(
			frappe.ValidationError, portal.submit_feedback, self.today_interview, "Recommend", "good", []
		)  # a skill is unrated
		name = portal.submit_feedback(
			self.today_interview, "Recommend", "Strong", [{"skill": "_Test Sched Skill", "rating": 4}]
		)
		doc = frappe.get_doc("Interview Feedback", name)
		self.assertEqual((doc.docstatus, doc.interviewer, doc.result), (1, self.me, "Recommend"))
		self.assertAlmostEqual(doc.skill_assessment[0].rating, 0.8)

		again = portal.get_my_interview(self.today_interview)
		self.assertEqual(again["my_feedback"], "Recommend")
		self.assertFalse(again["can_give_feedback"])
		self.assertRaises(
			frappe.ValidationError, portal.submit_feedback, self.today_interview, "Recommend", "again", [{"skill": "_Test Sched Skill", "rating": 5}]
		)

	def test_the_uploaded_cv_opens_for_my_interviewer_only(self):
		cv = frappe.get_doc(
			{"doctype": "File", "file_name": "cv_portal.txt", "content": b"cv text", "is_private": 1}
		).insert(ignore_permissions=True)
		frappe.db.set_value("Job Applicant", self.applicant.name, "resume_attachment", cv.file_url)
		frappe.db.set_value("Interview", self.today_interview, "resume_link", None)
		self.as_me()
		portal.download_resume(self.today_interview)
		self.assertEqual(frappe.response["filename"], "cv_portal.txt")
		self.assertEqual(frappe.response["filecontent"], "cv text")
		self.assertEqual(frappe.response["display_content_as"], "inline")
		self.assertRaises(frappe.PermissionError, portal.download_resume, self.not_mine)

	def test_a_resume_link_on_the_web_is_passed_on_as_it_is(self):
		frappe.db.set_value("Interview", self.today_interview, "resume_link", "https://example.com/cv.pdf")
		self.as_me()
		self.assertEqual(portal.get_my_interview(self.today_interview)["resume_url"], "https://example.com/cv.pdf")
		self.assertRaises(frappe.DoesNotExistError, portal.download_resume, self.today_interview)

	def test_a_result_is_required(self):
		self.as_me()
		self.assertRaises(
			frappe.ValidationError, portal.submit_feedback, self.today_interview, "Maybe", "", [{"skill": "_Test Sched Skill", "rating": 3}]
		)

	def test_asking_for_another_time_is_kept_on_the_interview(self):
		self.as_me()
		portal.request_another_time(self.today_interview, "I have a clash", "Tomorrow 2pm")
		comments = frappe.get_all(
			"Comment", filters={"reference_doctype": "Interview", "reference_name": self.today_interview, "comment_type": "Comment"}, pluck="content"
		)
		self.assertTrue(any("I have a clash" in c for c in comments))
		self.assertRaises(frappe.ValidationError, portal.request_another_time, self.today_interview, "  ")

	def test_the_link_in_the_e_mail_suits_the_person(self):
		self.assertIn("/desk/interview/", portal.portal_link(self.me, self.today_interview))  # no employee record: the desk
		employee = frappe.get_doc(
			{"doctype": "Employee", "first_name": "Portal", "company": frappe.db.get_value("Company", {}, "name"), "status": "Active",
			 "date_of_joining": "2026-01-01", "gender": "Male", "date_of_birth": "1995-01-01", "user_id": self.me}
		)
		employee.flags.ignore_mandatory = True
		employee.insert()
		self.assertIn(f"/hrms/interviews/{self.today_interview}", portal.portal_link(self.me, self.today_interview))
