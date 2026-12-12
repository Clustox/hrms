# Copyright (c) 2026, Clustox and contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, now_datetime

from hrms.ats.mail import send_candidate_email
from hrms.ats.mail import render_template
from hrms.ats.offer_response import awaiting_offer, check_link, offer_details, offer_links, respond
from hrms.ats.test_offer_approval import APPROVER, RECRUITER, do, make_offer, make_user
from hrms.ats.test_pipeline import make_job
from hrms.ats.test_stage_logic import new_applicant

# the function behind the rate limiter, which needs a web request
respond_directly = getattr(respond, "__wrapped__", respond)


def answer(offer, token, choice):
	"""What the page does when the candidate confirms: a guest calls respond."""
	frappe.set_user("Guest")
	try:
		return respond_directly(offer, token, choice)
	finally:
		frappe.set_user("Administrator")


class TestOfferAnswerLinks(IntegrationTestCase):
	def setUp(self):
		self.job = make_job("_Test Offer Link").insert()
		self.applicant = new_applicant(self.job, f"link.{frappe.generate_hash(length=6)}@example.com")
		self.recruiter, self.approver = make_user(RECRUITER), make_user(APPROVER)

	def approved_offer(self):
		offer = make_offer(self.applicant, by=self.recruiter)
		do(self.recruiter, offer, "Send for Approval")
		do(self.approver, offer, "Approve")
		return offer

	def token_of(self, links):
		return links["accept_link"].split("token=")[1].split("&")[0]

	def stage(self):
		return frappe.db.get_value("Job Applicant", self.applicant.name, "pipeline_stage")

	def test_no_links_without_an_approved_offer(self):
		self.assertEqual(offer_links(self.applicant.name)["accept_link"], "")
		offer = make_offer(self.applicant, by=self.recruiter)  # a draft
		self.assertEqual(offer_links(self.applicant.name)["accept_link"], "")
		do(self.recruiter, offer, "Send for Approval")  # pending
		self.assertEqual(offer_links(self.applicant.name)["accept_link"], "")

	def test_an_approved_offer_gets_an_accept_and_a_decline_link(self):
		offer = self.approved_offer()
		links = offer_links(self.applicant.name)
		self.assertIn(f"/offer-response?offer={offer.name}&token=", links["accept_link"])
		self.assertTrue(links["accept_link"].endswith("&answer=accept"))
		self.assertTrue(links["reject_link"].endswith("&answer=reject"))
		self.assertTrue(links["offer_link_expiry"])

	def test_the_offer_email_carries_the_salary_and_the_terms(self):
		offer = make_offer(self.applicant, by=self.recruiter)
		term = frappe.get_all("Offer Term", pluck="name", limit=1)[0]
		doc = frappe.get_doc("Job Offer", offer.name)
		doc.offered_salary = 250000
		doc.append("offer_terms", {"offer_term": term, "value": "30 days & a <b>test</b>"})
		doc.save()
		do(self.recruiter, offer, "Send for Approval")
		do(self.approver, offer, "Approve")
		details = offer_details(self.applicant.name)
		self.assertIn("250,000", details["offer_salary"])
		self.assertEqual(details["offer_terms"], [{"term": term, "value": "30 days & a test"}])
		_subject, message = render_template("ATS Offer", frappe.get_doc("Job Applicant", self.applicant.name))
		self.assertIn("The main terms of your offer", message)
		self.assertIn("250,000", message)
		self.assertIn(term, message)
		self.assertIn("30 days &amp; a test", message)  # what HR types is escaped

	def test_an_offer_with_no_salary_or_terms_leaves_the_panel_out(self):
		self.approved_offer_without_salary()
		details = offer_details(self.applicant.name)
		self.assertEqual(details["offer_terms"], [])
		_subject, message = render_template("ATS Offer", frappe.get_doc("Job Applicant", self.applicant.name))
		self.assertNotIn("The main terms of your offer", message)

	def approved_offer_without_salary(self):
		offer = make_offer(self.applicant, by=self.recruiter)
		frappe.db.set_value("Job Offer", offer.name, {"offered_salary": 0, "workflow_state": "Pending Approval"})
		do(self.approver, offer, "Approve")
		frappe.db.set_value("Job Offer", offer.name, "offered_salary", 0)

	def test_a_link_already_sent_keeps_working_when_the_links_are_made_again(self):
		self.approved_offer()
		self.assertEqual(self.token_of(offer_links(self.applicant.name)), self.token_of(offer_links(self.applicant.name)))

	def test_an_expired_code_is_replaced_by_a_new_one(self):
		offer = self.approved_offer()
		first = self.token_of(offer_links(self.applicant.name))
		frappe.db.set_value("Job Offer", offer.name, "response_expires_on", add_days(now_datetime(), -1))
		self.assertNotEqual(first, self.token_of(offer_links(self.applicant.name)))

	def test_accepting_sets_the_offer_and_moves_the_card(self):
		offer = self.approved_offer()
		token = self.token_of(offer_links(self.applicant.name))
		frappe.set_value("Job Applicant", self.applicant.name, "pipeline_stage", "Offer Placed")
		self.assertEqual(answer(offer.name, token, "accept"), {"status": "Accepted"})
		offer.reload()
		self.assertEqual(offer.status, "Accepted")
		self.assertTrue(offer.responded_on)
		self.assertEqual(self.stage(), "Offer Accepted")

	def test_declining_sets_the_offer_and_moves_the_card(self):
		offer = self.approved_offer()
		token = self.token_of(offer_links(self.applicant.name))
		frappe.set_value("Job Applicant", self.applicant.name, "pipeline_stage", "Offer Placed")
		self.assertEqual(answer(offer.name, token, "reject"), {"status": "Rejected"})
		self.assertEqual(frappe.db.get_value("Job Offer", offer.name, "status"), "Rejected")
		self.assertEqual(self.stage(), "Offer Rejected")

	def test_a_wrong_code_changes_nothing(self):
		offer = self.approved_offer()
		offer_links(self.applicant.name)
		for token in ("", "wrong", "0" * 32):
			with self.subTest(token=token):
				with self.assertRaises(frappe.ValidationError):
					answer(offer.name, token, "accept")
		self.assertEqual(frappe.db.get_value("Job Offer", offer.name, "status"), "Awaiting Response")

	def test_a_code_for_another_offer_does_not_work(self):
		offer = self.approved_offer()
		token = self.token_of(offer_links(self.applicant.name))
		other_applicant = new_applicant(self.job, f"other.{frappe.generate_hash(length=6)}@example.com")
		other = make_offer(other_applicant, by=self.recruiter)
		do(self.recruiter, other, "Send for Approval")
		do(self.approver, other, "Approve")
		with self.assertRaises(frappe.ValidationError):
			answer(other.name, token, "accept")
		self.assertEqual(frappe.db.get_value("Job Offer", other.name, "status"), "Awaiting Response")
		self.assertEqual(frappe.db.get_value("Job Offer", offer.name, "status"), "Awaiting Response")

	def test_a_link_works_once(self):
		offer = self.approved_offer()
		token = self.token_of(offer_links(self.applicant.name))
		answer(offer.name, token, "accept")
		with self.assertRaises(frappe.ValidationError):
			answer(offer.name, token, "reject")
		self.assertEqual(frappe.db.get_value("Job Offer", offer.name, "status"), "Accepted")
		self.assertEqual(check_link(offer.name, token)[1], "answered")

	def test_an_expired_link_is_refused(self):
		offer = self.approved_offer()
		token = self.token_of(offer_links(self.applicant.name))
		frappe.db.set_value("Job Offer", offer.name, "response_expires_on", add_days(now_datetime(), -1))
		self.assertEqual(check_link(offer.name, token)[1], "expired")
		with self.assertRaises(frappe.ValidationError):
			answer(offer.name, token, "accept")

	def test_a_cancelled_offer_cannot_be_answered(self):
		offer = self.approved_offer()
		token = self.token_of(offer_links(self.applicant.name))
		do(self.approver, offer, "Cancel")
		self.assertEqual(check_link(offer.name, token)[1], "closed")
		with self.assertRaises(frappe.ValidationError):
			answer(offer.name, token, "accept")
		self.assertIsNone(awaiting_offer(self.applicant.name))

	def test_an_answer_other_than_accept_or_reject_is_refused(self):
		offer = self.approved_offer()
		token = self.token_of(offer_links(self.applicant.name))
		with self.assertRaises(frappe.ValidationError):
			answer(offer.name, token, "maybe")

	def test_the_offer_email_carries_both_links(self):
		offer = self.approved_offer()
		send_candidate_email(self.applicant.name, template="ATS Offer", system=True)
		content = frappe.get_all(
			"Communication", filters={"reference_doctype": "Job Applicant", "reference_name": self.applicant.name}, pluck="content", order_by="creation desc", limit=1
		)[0]
		token = frappe.db.get_value("Job Offer", offer.name, "response_token")
		self.assertIn(f"offer={offer.name}&amp;token={token}&amp;answer=accept", content.replace("&", "&amp;").replace("&amp;amp;", "&amp;"))
		self.assertIn("answer=reject", content)

	def test_the_offer_email_without_an_offer_has_no_links(self):
		send_candidate_email(self.applicant.name, template="ATS Offer", system=True)
		content = frappe.get_all(
			"Communication", filters={"reference_doctype": "Job Applicant", "reference_name": self.applicant.name}, pluck="content", order_by="creation desc", limit=1
		)[0]
		self.assertNotIn("offer-response", content)

	def test_the_offer_placed_stage_sends_the_offer_email_by_default(self):
		row = frappe.db.get_value("Job Pipeline Stage", {"parent": self.job.name, "stage_name": "Offer Placed"}, "auto_email_template")
		self.assertEqual(row, "ATS Offer")
