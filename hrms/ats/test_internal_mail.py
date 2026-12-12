# Copyright (c) 2026, Clustox and contributors
# See license.txt

import frappe
from frappe.tests import IntegrationTestCase

from hrms.ats.internal_mail import MESSAGES, restyle_notifications


def sample(**kw):
	doc = frappe._dict(
		doctype="Job Requisition",
		name="HR-HIREQ-00009",
		designation="Business Analyst <b>",
		department="Professional Services - Clustox",
		no_of_positions=1,
		requested_by_name="Hiring Manager",
		requested_by_dept=None,
		reason_for_requesting="Three <i>new</i> projects",
		status="Open & Approved",
		decided_by="Administrator",
		rejection_reason="Budget is frozen",
		hold_reason="Waiting for budget",
		approved_salary_lower=100000,
		approved_salary_upper=200000,
		applicant_name="Sara Khan",
		workflow_state="Rejected",
		approval_comment="Salary is too high",
	)
	doc.update(kw)
	return doc


def render(name, **kw):
	return frappe.render_template(MESSAGES[name], {"doc": sample(**kw), "frappe": frappe})


class TestInternalMail(IntegrationTestCase):
	def test_every_message_renders_with_no_template_left_over(self):
		for name in MESSAGES:
			with self.subTest(name=name):
				html = render(name)
				self.assertNotIn("{{", html)
				self.assertNotIn("{%", html)
				self.assertIn("Clustox", html)
				self.assertIn('class="btn"', html)

	def test_free_text_is_escaped(self):
		html = render("Job Requisition Submitted")
		self.assertIn("Business Analyst &lt;b&gt;", html)
		self.assertIn("Three &lt;i&gt;new&lt;/i&gt; projects", html)

	def test_requester_never_gets_the_approved_salary(self):
		self.assertNotIn("100,000", render("Job Requisition Decided"))
		self.assertNotIn("Approved salary", render("Job Requisition Decided"))

	def test_hr_gets_the_approved_salary_only_when_approved(self):
		self.assertIn("Approved salary", render("Job Requisition Decided (HR)"))
		self.assertNotIn("Approved salary", render("Job Requisition Decided (HR)", status="Rejected"))

	def test_reason_shown_for_rejection_and_hold_only(self):
		self.assertIn("Budget is frozen", render("Job Requisition Decided", status="Rejected"))
		self.assertIn("Waiting for budget", render("Job Requisition Decided", status="On Hold"))
		self.assertNotIn("Budget is frozen", render("Job Requisition Decided", status="Open & Approved"))

	def test_offer_comment_only_when_there_is_one(self):
		self.assertIn("Salary is too high", render("Job Offer Decided"))
		self.assertNotIn("Comment", render("Job Offer Decided", approval_comment=""))

	def test_restyle_replaces_only_the_message_and_keeps_the_sender(self):
		name = "Job Requisition Submitted"
		if not frappe.db.exists("Notification", name):
			self.skipTest("notification not installed")
		frappe.db.set_value("Notification", name, "message", "<p>old</p>")
		sender = frappe.db.get_value("Notification", name, "sender")
		restyle_notifications()
		self.assertEqual(frappe.db.get_value("Notification", name, "message"), MESSAGES[name])
		self.assertEqual(frappe.db.get_value("Notification", name, "sender"), sender)
