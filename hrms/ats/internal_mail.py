# Copyright (c) 2026, Clustox and contributors
# See license.txt
"""The e-mails sent to staff when a requisition or a job offer needs a decision, or has been decided.

They are stock Frappe Notifications. The workflows and notifications are created elsewhere (the
requisition patch and `offer_approval`); this only gives their messages the same look as the other ATS
e-mails (`email_layout`), and keeps doing so on every migrate. A site's own sender, CC rows and recipients
are left alone: only the message is replaced.
"""

import frappe

from hrms.ats.email_layout import button, buttons, details, layout, paragraph, small

COMPANY = "Clustox"
URL = "{{ frappe.utils.get_url_to_form(doc.doctype, doc.name) }}"
VERB = '{% set verb = {"Open & Approved": "approved", "Rejected": "rejected", "On Hold": "put on hold"}[doc.status] %}'
DECIDER = '{{ frappe.db.get_value("User", doc.decided_by, "full_name") or doc.decided_by }}'
REASON = (
	'{% if doc.status == "Rejected" %}{{ doc.rejection_reason | e }}{% elif doc.status == "On Hold" %}'
	"{{ doc.hold_reason | e }}{% endif %}"
)


def _fallback(url: str) -> str:
	return small("If the button does not work, copy this link into your browser:<br>" + url)


def _request_rows() -> list[tuple]:
	return [
		("Request", "{{ doc.name }}"),
		("Designation", "{{ doc.designation | e }}"),
		("Department", '{{ doc.department or "-" }}'),
		("Positions", "{{ doc.no_of_positions }}"),
	]


NEW_REQUEST = layout(
	paragraph("A new job requisition needs your decision.")
	+ details(
		[
			("Request", "{{ doc.name }}"),
			(
				"Requested by",
				'{{ doc.requested_by_name or doc.requested_by or "-" }}{% if doc.requested_by_dept %} ({{ doc.requested_by_dept }}){% endif %}',
			),
			*_request_rows()[1:],
			("Reason", '{{ (doc.reason_for_requesting or "-") | e }}'),
		]
	)
	+ paragraph("You can approve it, reject it or put it on hold.")
	+ buttons(button("Review the request", URL))
	+ _fallback(URL),
	company=COMPANY,
)

# The approved salary range is confidential to HR and the System Manager, so the message to the
# requester never carries it.
DECIDED_REQUESTER = layout(
	VERB
	+ paragraph("Your job requisition for <b>{{ doc.designation | e }}</b> was <b>{{ verb }}</b> by " + DECIDER + ".")
	+ details(
		[
			*_request_rows(),
			("Decision", "{{ doc.status }}"),
			("Reason", REASON, 'doc.status in ("Rejected", "On Hold")'),
		]
	)
	+ buttons(button("See your requests", "{{ frappe.utils.get_url('/hrms/job-requisitions') }}"))
	+ _fallback("{{ frappe.utils.get_url('/hrms/job-requisitions') }}"),
	company=COMPANY,
)

DECIDED_HR = layout(
	VERB
	+ paragraph("Job requisition <b>{{ doc.name }}</b> for <b>{{ doc.designation | e }}</b> was <b>{{ verb }}</b> by " + DECIDER + ".")
	+ details(
		[
			*_request_rows(),
			("Decision", "{{ doc.status }}"),
			(
				"Approved salary",
				"{{ frappe.utils.fmt_money(doc.approved_salary_lower) }} to {{ frappe.utils.fmt_money(doc.approved_salary_upper) }}",
				'doc.status == "Open & Approved"',
			),
			("Reason", REASON, 'doc.status in ("Rejected", "On Hold")'),
		]
	)
	+ buttons(button("Open the request", URL))
	+ _fallback(URL),
	company=COMPANY,
)

OFFER_ROWS = [
	("Offer", "{{ doc.name }}"),
	("Candidate", "{{ doc.applicant_name | e }}"),
	("Designation", "{{ doc.designation | e }}"),
]

OFFER_PENDING = layout(
	paragraph("A job offer is waiting for your decision.")
	+ details(
		[
			*OFFER_ROWS,
			("Offered salary", "{{ frappe.utils.fmt_money(doc.offered_salary) }}", "doc.offered_salary"),
			("Salary check", "{{ doc.salary_check | e }}", "doc.salary_check"),
		]
	)
	+ paragraph("You can approve it, or reject it with a comment.")
	+ buttons(button("Review the offer", URL))
	+ _fallback(URL),
	company=COMPANY,
)

OFFER_DECIDED = layout(
	paragraph("Job offer <b>{{ doc.name }}</b> for <b>{{ doc.applicant_name | e }}</b> was <b>{{ doc.workflow_state }}</b>.")
	+ details(
		[
			*OFFER_ROWS,
			("Decision", "{{ doc.workflow_state }}"),
			("Comment", "{{ doc.approval_comment | e }}", "doc.approval_comment"),
		]
	)
	+ buttons(button("Open the offer", URL))
	+ _fallback(URL),
	company=COMPANY,
)

MESSAGES = {
	"Job Requisition Submitted": NEW_REQUEST,
	"Job Requisition Decided": DECIDED_REQUESTER,
	"Job Requisition Decided (HR)": DECIDED_HR,
	"Job Offer Pending Approval": OFFER_PENDING,
	"Job Offer Decided": OFFER_DECIDED,
}


def restyle_notifications() -> None:
	"""after_migrate hook. Only the message of a notification that exists is replaced."""
	for name, message in MESSAGES.items():
		if frappe.db.exists("Notification", name) and frappe.db.get_value("Notification", name, "message") != message:
			frappe.db.set_value("Notification", name, "message", message, update_modified=False)
	frappe.db.commit()
