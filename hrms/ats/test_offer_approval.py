# Copyright (c) 2026, Clustox and contributors
# See license.txt

import frappe
from frappe.model.workflow import apply_workflow, get_transitions
from frappe.tests import IntegrationTestCase
from frappe.utils import today

from hrms.ats.offer_approval import APPROVED, CANCELLED, DRAFT, PENDING, REJECTED, WORKFLOW_NAME, _backfill_states
from hrms.ats.test_pipeline import make_job
from hrms.ats.test_stage_logic import new_applicant

RECRUITER, HR_USER, HR_MANAGER, APPROVER = "ATS Recruiter", "HR User", "HR Manager", "System Manager"


def make_user(*roles):
	email = f"offer.{frappe.generate_hash(length=8)}@example.com"
	return frappe.get_doc(
		{"doctype": "User", "email": email, "first_name": "Offer", "send_welcome_email": 0, "enabled": 1, "roles": [{"role": r} for r in roles]}
	).insert(ignore_permissions=True).name


def as_user(user, fn, *args, **kwargs):
	frappe.set_user(user)
	try:
		return fn(*args, **kwargs)
	finally:
		frappe.set_user("Administrator")


def make_offer(applicant, by="Administrator"):
	job = frappe.get_doc("Job Opening", applicant.job_title)

	def create():
		return frappe.get_doc(
			{
				"doctype": "Job Offer",
				"job_applicant": applicant.name,
				"applicant_name": applicant.applicant_name,
				"offer_date": today(),
				"designation": job.designation,
				"company": job.company,
				"offered_salary": 100000,
			}
		).insert()

	return as_user(by, create)


def do(user, offer, action):
	"""The workflow button `action`, pressed by `user`. Returns the reloaded offer."""
	as_user(user, lambda: apply_workflow(frappe.get_doc("Job Offer", offer.name), action))
	return frappe.get_doc("Job Offer", offer.name)


def actions(user, offer):
	return as_user(user, lambda: sorted({t.action for t in get_transitions(frappe.get_doc("Job Offer", offer.name))}))


class TestJobOfferApproval(IntegrationTestCase):
	def setUp(self):
		self.job = make_job("_Test Offer Approval").insert()
		self.applicant = new_applicant(self.job, f"offer.{frappe.generate_hash(length=6)}@example.com")
		self.recruiter = make_user(RECRUITER)
		self.hr_user = make_user(HR_USER)
		self.approver = make_user(APPROVER)

	def test_the_workflow_is_set_up_with_only_the_system_manager_deciding(self):
		wf = frappe.get_doc("Workflow", WORKFLOW_NAME)
		self.assertTrue(wf.is_active)
		decided = {t.allowed for t in wf.transitions if t.action in ("Approve", "Reject")}
		self.assertEqual(decided, {APPROVER})

	def test_a_recruiter_drafts_an_offer(self):
		offer = make_offer(self.applicant, by=self.recruiter)
		self.assertEqual((offer.workflow_state, offer.docstatus), (DRAFT, 0))

	def test_ac_6_2_the_system_manager_approves_and_the_offer_is_submitted(self):
		offer = make_offer(self.applicant, by=self.recruiter)
		offer = do(self.recruiter, offer, "Send for Approval")
		self.assertEqual((offer.workflow_state, offer.docstatus), (PENDING, 0))
		offer = do(self.approver, offer, "Approve")
		self.assertEqual((offer.workflow_state, offer.docstatus), (APPROVED, 1))

	def test_ac_6_3_recruiters_and_hr_cannot_approve_or_reject(self):
		offer = make_offer(self.applicant, by=self.recruiter)
		do(self.recruiter, offer, "Send for Approval")
		for user in (self.recruiter, self.hr_user, make_user(HR_MANAGER)):
			with self.subTest(user=user):
				self.assertFalse({"Approve", "Reject"} & set(actions(user, offer)))
				with self.assertRaises(frappe.ValidationError):
					do(user, offer, "Approve")
		self.assertEqual(frappe.db.get_value("Job Offer", offer.name, "workflow_state"), PENDING)
		self.assertEqual({"Approve", "Reject"}, set(actions(self.approver, offer)))

	def test_an_offer_cannot_be_submitted_without_approval(self):
		offer = make_offer(self.applicant, by=self.hr_user)
		frappe.flags.in_test = False  # the rule is off while tests run, so turn it on for this check
		try:
			with self.assertRaises(frappe.ValidationError):
				as_user(self.hr_user, lambda: frappe.get_doc("Job Offer", offer.name).submit())
		finally:
			frappe.flags.in_test = True
		self.assertEqual(frappe.db.get_value("Job Offer", offer.name, "docstatus"), 0)

	def test_ac_6_4_a_rejection_needs_a_reason_and_the_recruiter_can_revise(self):
		offer = make_offer(self.applicant, by=self.recruiter)
		do(self.recruiter, offer, "Send for Approval")
		with self.assertRaises(frappe.ValidationError):
			do(self.approver, offer, "Reject")  # no reason written
		self.assertEqual(frappe.db.get_value("Job Offer", offer.name, "workflow_state"), PENDING)

		frappe.db.set_value("Job Offer", offer.name, "approval_comment", "Salary is above the band")
		offer = do(self.approver, offer, "Reject")
		self.assertEqual((offer.workflow_state, offer.docstatus), (REJECTED, 0))
		self.assertEqual(offer.approval_comment, "Salary is above the band")

		self.assertEqual(actions(self.recruiter, offer), ["Revise"])
		offer = do(self.recruiter, offer, "Revise")
		self.assertEqual(offer.workflow_state, DRAFT)

	def test_the_same_person_may_draft_and_approve(self):
		both = make_user(HR_MANAGER, APPROVER)
		offer = make_offer(self.applicant, by=both)
		offer = do(both, offer, "Send for Approval")
		offer = do(both, offer, "Approve")
		self.assertEqual(offer.workflow_state, APPROVED)

	def test_an_approved_offer_can_be_cancelled(self):
		offer = make_offer(self.applicant, by=self.recruiter)
		do(self.recruiter, offer, "Send for Approval")
		do(self.approver, offer, "Approve")
		offer = do(self.approver, offer, "Cancel")
		self.assertEqual((offer.workflow_state, offer.docstatus), (CANCELLED, 2))

	def test_offers_from_before_the_workflow_get_a_state(self):
		offer = make_offer(self.applicant)
		frappe.db.set_value("Job Offer", offer.name, "workflow_state", None)
		_backfill_states()
		self.assertEqual(frappe.db.get_value("Job Offer", offer.name, "workflow_state"), DRAFT)

	def test_the_approval_notifications_exist_for_the_right_people(self):
		pending = frappe.get_doc("Notification", "Job Offer Pending Approval")
		self.assertEqual([r.receiver_by_role for r in pending.recipients], [APPROVER])
		decided = frappe.get_doc("Notification", "Job Offer Decided")
		self.assertEqual([r.receiver_by_document_field for r in decided.recipients], ["owner"])


class TestOfferPlacedNeedsAnApprovedOffer(IntegrationTestCase):
	def setUp(self):
		self.job = make_job("_Test Offer Placed").insert()
		self.applicant = new_applicant(self.job, f"placed.{frappe.generate_hash(length=6)}@example.com")
		self.recruiter = make_user(RECRUITER)
		self.approver = make_user(APPROVER)
		frappe.set_value("Job Applicant", self.applicant.name, "pipeline_stage", "Ready to Offer")
		frappe.flags.in_test = False  # the rule is off while tests run, so turn it on for these checks

	def tearDown(self):
		frappe.flags.in_test = True

	def place(self):
		frappe.set_value("Job Applicant", self.applicant.name, "pipeline_stage", "Offer Placed")

	def stage(self):
		return frappe.db.get_value("Job Applicant", self.applicant.name, "pipeline_stage")

	def test_ac_7_1_no_offer_means_no_offer_placed(self):
		with self.assertRaises(frappe.ValidationError):
			self.place()
		self.assertEqual(self.stage(), "Ready to Offer")

	def test_a_draft_or_pending_offer_is_not_enough(self):
		offer = make_offer(self.applicant, by=self.recruiter)
		with self.assertRaises(frappe.ValidationError):
			self.place()
		do(self.recruiter, offer, "Send for Approval")
		with self.assertRaises(frappe.ValidationError):
			self.place()
		self.assertEqual(self.stage(), "Ready to Offer")

	def test_an_approved_offer_lets_the_card_move(self):
		offer = make_offer(self.applicant, by=self.recruiter)
		do(self.recruiter, offer, "Send for Approval")
		do(self.approver, offer, "Approve")
		self.place()
		self.assertEqual(self.stage(), "Offer Placed")

	def test_a_rejected_offer_does_not_count(self):
		offer = make_offer(self.applicant, by=self.recruiter)
		do(self.recruiter, offer, "Send for Approval")
		frappe.db.set_value("Job Offer", offer.name, "approval_comment", "No")
		do(self.approver, offer, "Reject")
		with self.assertRaises(frappe.ValidationError):
			self.place()
