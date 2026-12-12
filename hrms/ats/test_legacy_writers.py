# Copyright (c) 2026, Clustox and contributors
# See license.txt

from types import SimpleNamespace

import frappe
from frappe.tests import IntegrationTestCase

from hrms.ats.pipeline import set_applicant_status
from hrms.ats.test_pipeline import make_job, skip_offer_check
from hrms.ats.test_stage_logic import history, move_stage, new_applicant
from hrms.hr.doctype.job_offer.job_offer import update_job_applicant
from hrms.overrides.employee_master import update_job_applicant_and_offer


def job_requiring_phone_at(stage, title):
	job = make_job(title).insert()
	for row in job.pipeline_stages:
		if row.stage_name == stage:
			row.required_fields = "phone_number"
	job.save()
	return job


class TestJobOfferWriter(IntegrationTestCase):
	def setUp(self):
		skip_offer_check(self)

	def test_accepted_offer_moves_to_the_hired_stage(self):
		job = make_job("_Test Offer Accepted").insert()
		name = new_applicant(job, "offer.accept@example.com").name
		move_stage(name, "Offer Placed")
		update_job_applicant("Accepted", name)
		doc = frappe.get_doc("Job Applicant", name)
		self.assertEqual((doc.pipeline_stage, doc.status), ("Offer Accepted", "Accepted"))
		self.assertEqual(history(name)[-1], ("Offer Placed", "Offer Accepted"))

	def test_declined_offer_moves_the_candidate_to_offer_rejected(self):
		job = make_job("_Test Offer Declined").insert()
		name = new_applicant(job, "offer.decline@example.com").name
		move_stage(name, "Offer Placed")
		update_job_applicant("Rejected", name)
		doc = frappe.get_doc("Job Applicant", name)
		self.assertEqual((doc.pipeline_stage, doc.status, doc.is_dropped), ("Offer Rejected", "Rejected", 0))
		self.assertEqual(history(name)[-1], ("Offer Placed", "Offer Rejected"))

	def test_other_offer_statuses_do_nothing(self):
		job = make_job("_Test Offer Other").insert()
		name = new_applicant(job, "offer.other@example.com").name
		update_job_applicant("Awaiting Response", name)
		self.assertEqual(frappe.db.get_value("Job Applicant", name, "pipeline_stage"), "New Candidates")

	def test_repeated_offer_update_changes_nothing(self):
		job = make_job("_Test Offer Repeat").insert()
		name = new_applicant(job, "offer.repeat@example.com").name
		move_stage(name, "Offer Placed")
		update_job_applicant("Accepted", name)
		count = len(history(name))
		update_job_applicant("Accepted", name)
		self.assertEqual(len(history(name)), count)

	def test_offer_result_ignores_required_fields(self):
		job = job_requiring_phone_at("Offer Accepted", "_Test Offer Required")
		name = new_applicant(job, "offer.required@example.com").name  # no phone
		move_stage(name, "Offer Placed")
		update_job_applicant("Accepted", name)
		self.assertEqual(frappe.db.get_value("Job Applicant", name, "pipeline_stage"), "Offer Accepted")


class TestEmployeeHookWriter(IntegrationTestCase):
	def test_creating_an_employee_moves_the_applicant_to_the_hired_stage(self):
		job = make_job("_Test Employee Hook").insert()
		name = new_applicant(job, "employee.hook@example.com").name
		move_stage(name, "Final Interview")
		update_job_applicant_and_offer(SimpleNamespace(job_applicant=name))
		doc = frappe.get_doc("Job Applicant", name)
		self.assertEqual((doc.pipeline_stage, doc.status), ("Onboarding", "Accepted"))
		self.assertEqual(history(name)[-1], ("Final Interview", "Onboarding"))

	def test_hook_without_an_applicant_does_nothing(self):
		update_job_applicant_and_offer(SimpleNamespace(job_applicant=None))

	def test_applicant_with_accepted_status_still_moves_on_to_hired(self):
		job = make_job("_Test Employee Hook 2").insert()
		name = new_applicant(job, "employee.hook2@example.com").name
		move_stage(name, "Ready to Offer")  # maps to Accepted already
		update_job_applicant_and_offer(SimpleNamespace(job_applicant=name))
		self.assertEqual(frappe.db.get_value("Job Applicant", name, "pipeline_stage"), "Onboarding")

	def test_already_hired_applicant_is_untouched(self):
		job = make_job("_Test Employee Hook 3").insert()
		name = new_applicant(job, "employee.hook3@example.com").name
		move_stage(name, "Onboarding")
		count = len(history(name))
		update_job_applicant_and_offer(SimpleNamespace(job_applicant=name))
		self.assertEqual(len(history(name)), count)


class TestSetApplicantStatus(IntegrationTestCase):
	def test_unchanged_status_is_a_no_op(self):
		job = make_job("_Test Set Status").insert()
		name = new_applicant(job, "set.status@example.com").name
		set_applicant_status(name, "Open")
		self.assertEqual(len(history(name)), 1)


class TestHiredAndOnHoldStages(IntegrationTestCase):
	def setUp(self):
		skip_offer_check(self)
		self.job = make_job("_Test Hired Hold").insert()

	def test_offer_accepted_then_employee_created_ends_in_hired(self):
		name = new_applicant(self.job, "hired.flow@example.com").name
		move_stage(name, "Offer Placed")
		update_job_applicant("Accepted", name)
		self.assertEqual(frappe.db.get_value("Job Applicant", name, "pipeline_stage"), "Offer Accepted")
		update_job_applicant_and_offer(SimpleNamespace(job_applicant=name))
		self.assertEqual(frappe.db.get_value("Job Applicant", name, "pipeline_stage"), "Onboarding")
		self.assertEqual(history(name)[-1], ("Offer Accepted", "Onboarding"))

	def test_offer_accepted_never_moves_a_hired_candidate_backwards(self):
		name = new_applicant(self.job, "hired.back@example.com").name
		move_stage(name, "Onboarding")
		update_job_applicant("Accepted", name)
		self.assertEqual(frappe.db.get_value("Job Applicant", name, "pipeline_stage"), "Onboarding")

	def test_offer_accepted_from_an_early_stage_goes_to_offer_accepted(self):
		name = new_applicant(self.job, "hired.early@example.com").name
		move_stage(name, "Final Interview")
		update_job_applicant("Accepted", name)
		self.assertEqual(frappe.db.get_value("Job Applicant", name, "pipeline_stage"), "Offer Accepted")

	def test_on_hold_is_a_stage_that_sets_the_hold_status(self):
		name = new_applicant(self.job, "on.hold@example.com").name
		doc = move_stage(name, "On Hold")
		self.assertEqual((doc.pipeline_stage, doc.status), ("On Hold", "Hold"))

	def test_hired_stage_counts_as_accepted(self):
		name = new_applicant(self.job, "hired.status@example.com").name
		doc = move_stage(name, "Onboarding")
		self.assertEqual((doc.pipeline_stage, doc.status), ("Onboarding", "Accepted"))


class TestHoldAndDocumentStages(IntegrationTestCase):
	def setUp(self):
		skip_offer_check(self)
		self.job = make_job("_Test Hold Back").insert()

	def test_default_stages_follow_the_document(self):
		names = [s.stage_name for s in self.job.pipeline_stages]
		self.assertEqual(names[-1], "Onboarding")
		self.assertEqual(names[-2], "On Hold")
		for stage in ("Offer Rejected", "Rejected after Technical Interview", "Rejected after Final Interview"):
			self.assertIn(stage, names)
		types = {s.stage_name: s.stage_type for s in self.job.pipeline_stages}
		self.assertEqual((types["Onboarding"], types["Offer Rejected"]), ("Hired", "Rejected"))

	def test_hold_remembers_the_stage_and_moves_back(self):
		from hrms.ats.pipeline import move_back_from_hold

		name = new_applicant(self.job, "hold.back@example.com").name
		move_stage(name, "1st Technical Interview")
		move_stage(name, "On Hold")
		self.assertEqual(frappe.db.get_value("Job Applicant", name, "held_from_stage"), "1st Technical Interview")
		self.assertEqual(move_back_from_hold(name), "1st Technical Interview")
		doc = frappe.get_doc("Job Applicant", name)
		self.assertEqual((doc.pipeline_stage, doc.status, doc.held_from_stage), ("1st Technical Interview", "Shortlisted", None))

	def test_move_back_needs_a_candidate_on_hold(self):
		from hrms.ats.pipeline import move_back_from_hold

		name = new_applicant(self.job, "not.held@example.com").name
		with self.assertRaises(frappe.ValidationError):
			move_back_from_hold(name)

	def test_declined_offer_goes_to_offer_rejected(self):
		name = new_applicant(self.job, "offer.declined@example.com").name
		move_stage(name, "Offer Placed")
		set_applicant_status(name, "Rejected", "Offer")
		self.assertEqual(frappe.db.get_value("Job Applicant", name, "pipeline_stage"), "Offer Rejected")
