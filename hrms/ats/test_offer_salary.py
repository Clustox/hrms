# Copyright (c) 2026, Clustox and contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from hrms.ats.internal_mail import MESSAGES
from hrms.ats.offer_approval import (
	DRAFT,
	PENDING,
	check_salary,
	salary_check_text,
	salary_position,
)
from hrms.ats.roles import SALARY_FIELDS

RANGE = "hrms.ats.offer_approval.approved_range"


def offer(**values):
	return frappe._dict(
		{"doctype": "Job Offer", "name": "HR-OFF-X", "applicant_name": "Sara", "designation": "QA", "company": None, "workflow_state": DRAFT, **values}
	)


class TestOfferSalary(IntegrationTestCase):
	def test_position_against_the_approved_range(self):
		with patch(RANGE, return_value=(100000, 200000)):
			self.assertEqual(salary_position(offer(offered_salary=150000)), "within")
			self.assertEqual(salary_position(offer(offered_salary=100000)), "within")
			self.assertEqual(salary_position(offer(offered_salary=200000)), "within")
			self.assertEqual(salary_position(offer(offered_salary=250000)), "above")
			self.assertEqual(salary_position(offer(offered_salary=50000)), "below")

	def test_no_salary_and_no_range(self):
		self.assertEqual(salary_position(offer()), "none")
		self.assertEqual(salary_check_text(offer()), "")
		with patch(RANGE, return_value=None):
			self.assertEqual(salary_position(offer(offered_salary=1)), "no_range")
			self.assertIn("no approved salary range", salary_check_text(offer(offered_salary=1)))

	def test_the_check_text_names_the_range(self):
		with patch(RANGE, return_value=(100000, 200000)):
			text = salary_check_text(offer(offered_salary=250000))
		self.assertTrue(text.startswith("Above the approved range"))
		self.assertIn("100,000", text)
		self.assertIn("200,000", text)

	def test_an_offer_cannot_go_for_approval_without_a_salary(self):
		with self.assertRaises(frappe.ValidationError):
			check_salary(offer(workflow_state=PENDING))
		check_salary(offer(workflow_state=DRAFT))  # a draft may still be empty

	def test_the_check_is_saved_on_the_offer_and_going_above_is_not_blocked(self):
		doc = offer(workflow_state=PENDING, offered_salary=250000)
		with patch(RANGE, return_value=(100000, 200000)):
			check_salary(doc)
		self.assertTrue(doc.salary_check.startswith("Above"))

	def test_the_salary_fields_sit_at_the_restricted_level(self):
		self.assertEqual(SALARY_FIELDS["Job Offer"], ("offered_salary", "salary_check"))

	def test_the_approver_email_shows_the_salary_and_the_check(self):
		html = frappe.render_template(
			MESSAGES["Job Offer Pending Approval"],
			{"doc": offer(offered_salary=250000, salary_check="Above the approved range (X)."), "frappe": frappe},
		)
		self.assertIn("250,000", html)
		self.assertIn("Above the approved range (X).", html)
		bare = frappe.render_template(MESSAGES["Job Offer Pending Approval"], {"doc": offer(), "frappe": frappe})
		self.assertNotIn("Offered salary", bare)
