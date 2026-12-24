# Copyright (c) 2026, Clustox and contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, today

from hrms.ats.interview_calendar import (
	calendar_flags,
	check_slot,
	copy_meet_link,
	event_description,
	finish_new_interview_event,
	get_interview_event,
	is_online,
	sync_interview_event,
)
from hrms.ats.interview_invite import notify_interviewers
from hrms.ats.mail import send_candidate_email
from hrms.ats.test_interviewer_access import make_user
from hrms.ats.test_pipeline import make_job
from hrms.ats.test_stage_logic import new_applicant
from hrms.hr.doctype.job_applicant.job_applicant import schedule_interview


def new_interview(job, applicant, interviewers=(), **values):
	return frappe.get_doc(
		{
			"doctype": "Interview",
			"job_applicant": applicant.name,
			"job_opening": job.name,
			"designation": job.designation,
			"interview_type": frappe.get_all("Interview Type", pluck="name", limit=1)[0],
			"scheduled_on": add_days(today(), 3),
			"from_time": "11:00:00",
			"to_time": "12:00:00",
			"interview_details": [{"interviewer": u} for u in interviewers],
			**values,
		}
	).insert(ignore_permissions=True)


def latest_mail(applicant):
	return frappe.get_all(
		"Communication",
		filters={"reference_doctype": "Job Applicant", "reference_name": applicant.name},
		pluck="content",
		order_by="creation desc",
		limit=1,
	)[0]


class TestInterviewMode(IntegrationTestCase):
	def setUp(self):
		self.job = make_job("_Test Interview Mode").insert()
		self.applicant = new_applicant(self.job, f"mode.{frappe.generate_hash(length=6)}@example.com")
		self.interviewer = make_user()
		self.type = frappe.get_all("Interview Type", pluck="name", limit=1)[0]

	def schedule(self, **kwargs):
		# these tests compare ways of scheduling the same interview, so the one booked before is set aside:
		# a second open interview of a type is refused (see test_interview_scheduling)
		frappe.db.set_value("Interview", {"job_applicant": self.applicant.name}, "status", "Cancelled")
		return schedule_interview(
			self.applicant.name,
			self.type,
			add_days(today(), 3),
			"11:00:00",
			"12:00:00",
			[{"interviewer": self.interviewer}],
			**kwargs,
		)

	def test_an_interview_is_online_unless_it_says_onsite(self):
		name = self.schedule()
		self.assertTrue(is_online(frappe.get_doc("Interview", name)))
		name = self.schedule(interview_mode="Online")
		self.assertEqual(frappe.db.get_value("Interview", name, "interview_mode"), "Online")

	def test_an_onsite_interview_needs_a_location(self):
		with self.assertRaises(frappe.ValidationError):
			self.schedule(interview_mode="Onsite")
		with self.assertRaises(frappe.ValidationError):
			self.schedule(interview_mode="Onsite", interview_location="   ")
		name = self.schedule(interview_mode="Onsite", interview_location="Head office, Room 4")
		self.assertEqual(
			frappe.db.get_value("Interview", name, ["interview_mode", "interview_location"], as_dict=True),
			{"interview_mode": "Onsite", "interview_location": "Head office, Room 4"},
		)

	def test_the_mode_cannot_be_changed_once_the_interview_is_saved(self):
		name = self.schedule(interview_mode="Online")
		interview = frappe.get_doc("Interview", name)
		interview.interview_mode = "Onsite"
		interview.interview_location = "Head office"
		with self.assertRaises(frappe.CannotChangeConstantError):
			interview.save(ignore_permissions=True)
		self.assertEqual(frappe.db.get_value("Interview", name, "interview_mode"), "Online")

	def test_the_location_and_the_time_can_still_be_changed(self):
		name = self.schedule(interview_mode="Onsite", interview_location="Room 1")
		interview = frappe.get_doc("Interview", name)
		interview.interview_location = "Room 2"
		interview.save(ignore_permissions=True)
		self.assertEqual(frappe.db.get_value("Interview", name, "interview_location"), "Room 2")

	def test_only_online_or_onsite_is_accepted(self):
		with self.assertRaises(frappe.ValidationError):
			self.schedule(interview_mode="Phone")

	def test_only_an_online_interview_asks_google_for_a_meet_link(self):
		online = frappe.get_doc("Interview", self.schedule(interview_mode="Online"))
		onsite = frappe.get_doc("Interview", self.schedule(interview_mode="Onsite", interview_location="Office"))
		self.assertEqual(calendar_flags(online, "Cal")["add_video_conferencing"], 1)
		self.assertEqual(calendar_flags(onsite, "Cal")["add_video_conferencing"], 0)
		for interview in (online, onsite):  # both book the slot in the calendar
			self.assertEqual(calendar_flags(interview, "Cal")["sync_with_google_calendar"], 1)

	def test_the_calendar_event_names_the_location_of_an_onsite_interview(self):
		onsite = frappe.get_doc("Interview", self.schedule(interview_mode="Onsite", interview_location="Head office, Room 4"))
		self.assertIn("Location: Head office, Room 4", event_description(onsite))
		online = frappe.get_doc("Interview", self.schedule(interview_mode="Online"))
		self.assertNotIn("Location", event_description(online))

	def test_both_kinds_of_interview_book_a_calendar_slot(self):
		for kwargs in ({"interview_mode": "Online"}, {"interview_mode": "Onsite", "interview_location": "Office"}):
			with self.subTest(**kwargs):
				name = self.schedule(**kwargs)
				self.assertTrue(get_interview_event(name))

	def test_the_meet_link_google_made_is_kept_on_the_interview(self):
		interview = frappe.get_doc("Interview", self.schedule(interview_mode="Online"))
		event = get_interview_event(interview.name)
		frappe.db.set_value("Event", event, "google_meet_link", "https://meet.google.com/abc-defg-hij")
		self.assertEqual(copy_meet_link(interview, event), "https://meet.google.com/abc-defg-hij")
		self.assertEqual(frappe.db.get_value("Interview", interview.name, "meeting_link"), "https://meet.google.com/abc-defg-hij")

	def test_an_onsite_interview_has_no_meet_link(self):
		interview = frappe.get_doc("Interview", self.schedule(interview_mode="Onsite", interview_location="Office"))
		event = get_interview_event(interview.name)
		frappe.db.set_value("Event", event, "google_meet_link", "https://meet.google.com/abc-defg-hij")
		self.assertEqual(copy_meet_link(interview, event), "")

	def test_a_link_pasted_by_hand_is_not_replaced(self):
		interview = frappe.get_doc("Interview", self.schedule(interview_mode="Online"))
		interview.db_set("meeting_link", "https://meet.example.com/mine")
		interview.reload()
		event = get_interview_event(interview.name)
		frappe.db.set_value("Event", event, "google_meet_link", "https://meet.google.com/other")
		self.assertEqual(copy_meet_link(interview, event), "https://meet.example.com/mine")

	def test_the_invitation_is_sent_after_the_calendar_step_with_the_link(self):
		interview = frappe.get_doc("Interview", self.schedule(interview_mode="Online"))
		event = get_interview_event(interview.name)
		frappe.db.set_value("Event", event, "google_meet_link", "https://meet.google.com/abc-defg-hij")
		with patch("hrms.ats.interview_invite.send_invitation") as send:
			finish_new_interview_event(interview, event)
		send.assert_called_once()
		self.assertEqual(send.call_args.args[0].meeting_link, "https://meet.google.com/abc-defg-hij")

	def test_the_online_invitation_has_the_link_and_the_format(self):
		interview = new_interview(self.job, self.applicant, [self.interviewer], interview_mode="Online", meeting_link="https://meet.google.com/abc-defg-hij")
		send_candidate_email(self.applicant.name, template="ATS Interview Invitation", interview=interview.name, system=True)
		mail = latest_mail(self.applicant)
		self.assertIn("Online", mail)
		self.assertIn("Join the meeting", mail)
		self.assertIn("https://meet.google.com/abc-defg-hij", mail)

	def test_an_online_invitation_without_a_link_says_one_will_follow(self):
		interview = new_interview(self.job, self.applicant, [self.interviewer], interview_mode="Online")
		send_candidate_email(self.applicant.name, template="ATS Interview Invitation", interview=interview.name, system=True)
		mail = latest_mail(self.applicant)
		self.assertNotIn("Join the meeting", mail)
		self.assertIn("meeting link will be sent", mail)

	def test_the_onsite_invitation_has_the_location_and_no_meeting_button(self):
		interview = new_interview(
			self.job, self.applicant, [self.interviewer], interview_mode="Onsite", interview_location="Head office, Room 4", meeting_link="https://meet.google.com/ignored"
		)
		send_candidate_email(self.applicant.name, template="ATS Interview Invitation", interview=interview.name, system=True)
		mail = latest_mail(self.applicant)
		self.assertIn("Onsite", mail)
		self.assertIn("Head office, Room 4", mail)
		self.assertNotIn("Join the meeting", mail)
		self.assertNotIn("meet.google.com", mail)

	def test_the_interviewers_notice_says_where_or_gives_the_link(self):
		online = new_interview(self.job, self.applicant, [self.interviewer], interview_mode="Online", meeting_link="https://meet.google.com/abc-defg-hij")
		with patch("frappe.sendmail") as sendmail:
			notify_interviewers(online)
		message = sendmail.call_args.kwargs["message"]
		self.assertIn("Online", message)
		self.assertIn("Join the meeting", message)

		onsite = new_interview(self.job, self.applicant, [self.interviewer], interview_mode="Onsite", interview_location="Head office, Room 4")
		with patch("frappe.sendmail") as sendmail:
			notify_interviewers(onsite)
		message = sendmail.call_args.kwargs["message"]
		self.assertIn("Head office, Room 4", message)
		self.assertNotIn("Join the meeting", message)


class TestAvailabilityInTheDialog(IntegrationTestCase):
	def setUp(self):
		self.job = make_job("_Test Dialog Availability").insert()
		self.applicant = new_applicant(self.job, f"avail.{frappe.generate_hash(length=6)}@example.com")
		self.interviewer = make_user()

	def test_a_busy_interviewer_is_reported_and_the_save_is_not_blocked(self):
		new_interview(self.job, self.applicant, [self.interviewer], scheduled_on=add_days(today(), 5), from_time="15:00:00", to_time="16:00:00")
		result = check_slot([self.interviewer], add_days(today(), 5), "15:30:00", "16:30:00")
		self.assertIn(self.interviewer, result["busy"])
		self.assertIn("google_connected", result)

	def test_a_free_interviewer_is_not_reported(self):
		new_interview(self.job, self.applicant, [self.interviewer], scheduled_on=add_days(today(), 5), from_time="15:00:00", to_time="16:00:00")
		result = check_slot([self.interviewer], add_days(today(), 5), "17:00:00", "18:00:00")
		self.assertEqual(result["busy"], {})

	def test_google_calendar_not_connected_is_said_so(self):
		result = check_slot([self.interviewer], add_days(today(), 6), "10:00:00", "11:00:00")
		self.assertFalse(result["google_connected"])
