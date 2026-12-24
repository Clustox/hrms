"""Email to candidates, sent from the recruiter's own Gmail and recorded on the candidate's timeline.

Frappe already does the hard parts: Email Account and User Email hold the Google (OAuth) connection,
and communication.make sends a message and records it as a Communication on the document, with the
message id that lets a reply be matched back to it. This module adds the ATS part: four standard
templates with merge fields, picking the recruiter's own address as the sender, and a bulk send.

The recruiter connects their Gmail once (Email Account with Google sign-in, or User Email). Until
they do, mail goes out from the hiring sender in HR Settings, as it always has.
"""

import hashlib
import json

import frappe
from frappe import _
from frappe.core.doctype.communication.email import _make as make_system_communication
from frappe.core.doctype.communication.email import make as make_user_communication

from hrms.ats.email_layout import button, buttons, details, layout, paragraph, small

MAX_BULK = 100  # per call; keeps one click well under Gmail's daily sending limit

SIGN_OFF = paragraph("Kind regards,<br>{{ recruiter_name }}<br>{{ company }}", last=True)

TEMPLATES = {
	"ATS Acknowledgement": (
		"We received your application for {{ job_name }}",
		layout(
			paragraph("Dear {{ candidate_name }},")
			+ paragraph(
				"Thank you for applying for the <b>{{ job_name }}</b> position at <b>{{ company }}</b>. "
				"We have received your application and our team will review it."
			)
			+ paragraph("We will be in touch about the next steps. If you have any questions in the meantime, simply reply to this e-mail.")
			+ SIGN_OFF
		),
	),
	"ATS Interview Invitation": (
		"Interview invitation: {{ job_name }}",
		layout(
			paragraph("Dear {{ candidate_name }},")
			+ paragraph("We would like to invite you to an interview for the <b>{{ job_name }}</b> position at <b>{{ company }}</b>.")
			+ details(
				[
					("Date", "{{ interview_date }}"),
					("Time", "{{ interview_time }}"),
					("Format", "{{ interview_mode }}"),
					("Location", "{{ interview_location }}", "interview_location"),
				]
			)
			+ "{% if meet_link %}"
			+ buttons(button("Join the meeting", "{{ meet_link }}"))
			+ small("If the button does not work, copy this link into your browser:<br>{{ meet_link }}")
			+ "{% elif interview_mode == 'Online' %}"
			+ small("The meeting link will be sent to you before the interview.")
			+ "{% endif %}"
			+ paragraph("Please reply to this e-mail to confirm that this time suits you, or to suggest another.")
			+ SIGN_OFF
		),
	),
	"ATS Rejection": (
		"Your application for {{ job_name }}",
		layout(
			paragraph("Dear {{ candidate_name }},")
			+ paragraph(
				"Thank you for your interest in the <b>{{ job_name }}</b> position at <b>{{ company }}</b> and for the time you spent with us."
			)
			+ paragraph("After careful consideration we will not be taking your application forward. This is not a reflection of your potential, and we encourage you to apply for future roles that match your skills.")
			+ paragraph("We wish you every success.")
			+ SIGN_OFF
		),
	),
	"ATS Offer": (
		"Your job offer from {{ company }}: {{ job_name }}",
		layout(
			paragraph("Dear {{ candidate_name }},")
			+ paragraph(
				"We are pleased to offer you the position of <b>{{ job_name }}</b> at <b>{{ company }}</b>. "
				"Thank you for the time and care you put into the process."
			)
			+ "{% if offer_salary or offer_terms %}"
			+ paragraph("The main terms of your offer:")
			+ details(
				[("Salary", "{{ offer_salary }}", "offer_salary")],
				each=("offer_terms", "{{ item.term | e }}", "{{ item.value | e }}"),
			)
			+ "{% endif %}"
			+ "{% if accept_link %}"
			+ paragraph("Please let us know your decision by <b>{{ offer_link_expiry }}</b>. It takes one click:")
			+ buttons(button("Accept the offer", "{{ accept_link }}"), button("Decline the offer", "{{ reject_link }}", primary=False))
			+ small(
				"You will be asked to confirm before your answer is recorded. If the buttons do not work, copy one of these links into your browser:"
				"<br>Accept: {{ accept_link }}<br>Decline: {{ reject_link }}"
			)
			+ "{% else %}"
			+ paragraph("We will send you the details of the offer shortly.")
			+ "{% endif %}"
			+ paragraph("If you have any questions, simply reply to this e-mail.")
			+ SIGN_OFF
		),
	),
}

# Earlier stock versions of these templates, as a short fingerprint of subject and message. A template that
# still holds exactly one of them was never edited by HR, so it is upgraded to the current text.
OLD_STOCK_VERSIONS = {
	"ATS Acknowledgement": {"36066ec0795cf99c"},
	"ATS Interview Invitation": {"526e3f098b10f300", "6b68a864ba968670"},
	"ATS Rejection": {"897968354bcd28a2"},
	"ATS Offer": {"0b06a3169ab8a682", "11ef83f75e4a8c34", "f60452ee3bf7f7fd", "3629dbc5df30c5dd"},
}


def fingerprint(subject: str, response: str) -> str:
	return hashlib.sha256(f"{subject}\x00{response}".encode()).hexdigest()[:16]


def seed_email_templates(commit: bool = True) -> None:
	"""after_migrate hook: create the standard templates that are missing. Templates HR has edited
	are never overwritten."""
	for name, (subject, response) in TEMPLATES.items():
		if not frappe.db.exists("Email Template", name):
			frappe.get_doc(
				{
					"doctype": "Email Template",
					"name": name,
					"subject": subject,
					"response": response,
					"reference_doctype": "Job Applicant",
				}
			).insert(ignore_permissions=True)
		else:
			current = frappe.db.get_value("Email Template", name, ["subject", "response"])
			if fingerprint(*current) in OLD_STOCK_VERSIONS.get(name, ()):
				frappe.db.set_value("Email Template", name, {"subject": subject, "response": response})
	if commit:
		frappe.db.commit()


# ---- building the message


def meeting_link(interview) -> str:
	"""The link for an online interview: the one on the interview, else the Meet link of its calendar Event."""
	if (interview.get("interview_mode") or "Online") != "Online":
		return ""
	if interview.get("meeting_link"):
		return interview.meeting_link
	event = frappe.db.get_value("Event", {"reference_doctype": "Interview", "reference_docname": interview.name}, "google_meet_link")
	return event or ""


def clock(value) -> str:
	"""A time of day as 11:00 AM."""
	return frappe.utils.get_time(value).strftime("%I:%M %p").lstrip("0")


def template_context(applicant, interview: str | None = None) -> dict:
	"""What a template can use: candidate_name, job_name, company, stage_name, recruiter_name, and for
	an interview the interview_date, interview_time, interview_type and meet_link."""
	job = frappe.db.get_value("Job Opening", applicant.job_title, ["job_title", "company"], as_dict=True) or {}
	context = {
		**applicant.as_dict(),
		"candidate_name": applicant.applicant_name,
		"job_name": job.get("job_title"),
		"company": job.get("company"),
		"stage_name": applicant.get("pipeline_stage"),
		"recruiter_name": frappe.utils.get_fullname(frappe.session.user),
		"interview_date": "",
		"interview_time": "",
		"interview_type": "",
		"meet_link": "",
		"interview_mode": "",
		"interview_location": "",
	}
	from hrms.ats.offer_response import offer_links

	context.update(offer_links(applicant.name))  # Accept and Decline links, when an approved offer is waiting
	from hrms.ats.offer_response import offer_details

	context.update(offer_details(applicant.name))  # the salary and the terms of that offer
	if interview:
		doc = frappe.get_doc("Interview", interview)
		context.update(
			{
				"interview_date": frappe.utils.formatdate(doc.scheduled_on),
				"interview_time": f"{clock(doc.from_time)} - {clock(doc.to_time)}",
				"interview_type": doc.interview_type,
				"meet_link": meeting_link(doc),
				"interview_mode": doc.get("interview_mode") or "Online",
				"interview_location": doc.get("interview_location") or "",
			}
		)
	return context


def render_template(template: str, applicant, interview: str | None = None) -> tuple[str, str]:
	"""Subject and message of a template for one applicant."""
	email = frappe.get_doc("Email Template", template).get_formatted_email(template_context(applicant, interview))
	return email["subject"], email["message"]


def connected_sender(user: str) -> str | None:
	"""The address the user sends from: the outgoing Email Account they connected with their Google
	sign-in (its Connected User), else the one that carries their own address, else one they list under
	User Email."""
	mine = frappe.db.get_value("Email Account", {"connected_user": user, "enable_outgoing": 1}, "email_id")
	if mine:
		return mine
	address = frappe.db.get_value("User", user, "email")
	if address and frappe.db.exists("Email Account", {"email_id": address, "enable_outgoing": 1}):
		return address
	return frappe.db.get_value("User Email", {"parent": user, "enable_outgoing": 1}, "email_id")


def pick_sender(user: str) -> str | None:
	"""Who a message is sent as: the recruiter's own connected address, else the hiring sender in HR
	Settings, else None (the default outgoing account)."""
	return connected_sender(user) or frappe.db.get_single_value("HR Settings", "hiring_sender_email") or None


# ---- sending


def send_candidate_email(
	job_applicant: str,
	template: str | None = None,
	subject: str | None = None,
	content: str | None = None,
	interview: str | None = None,
	system: bool = False,
) -> dict:
	"""Send an email to a candidate and record it on their timeline.

	Give a template, or a subject and content. A user-initiated send needs the right to email the
	applicant; system=True is for mail the pipeline sends by itself (such as the email on entering a
	stage), which has no signed-in recruiter to check."""
	applicant = frappe.get_doc("Job Applicant", job_applicant)
	if not applicant.email_id:
		frappe.throw(_("{0} has no email address.").format(applicant.applicant_name or applicant.name))
	if template:
		subject, content = render_template(template, applicant, interview)
	if not (subject and content):
		frappe.throw(_("Give a template, or a subject and a message."))

	user = frappe.session.user
	sender = pick_sender(user)
	send = make_system_communication if system else make_user_communication
	result = send(
		doctype="Job Applicant",
		name=applicant.name,
		content=content,
		subject=subject,
		sender=sender,
		sender_full_name=frappe.utils.get_fullname(user) if sender else None,
		recipients=[applicant.email_id],
		send_email=True,
	)
	return {"communication": result.get("name"), "sender": sender, "recipient": applicant.email_id}


@frappe.whitelist()
def send_template_email(job_applicant: str, template: str, interview: str | None = None) -> dict:
	"""Send one template email to one candidate."""
	return send_candidate_email(job_applicant, template=template, interview=interview)


@frappe.whitelist()
def send_bulk_email(template: str, applicants: str | list) -> dict:
	"""Send a template email to many candidates, one message each (each recorded on that candidate's
	timeline). One that cannot be sent does not stop the rest. Returns how many went out and which
	were skipped, with the reason."""
	names = json.loads(applicants) if isinstance(applicants, str) else list(applicants or [])
	names = list(dict.fromkeys(names))  # the same candidate twice gets one email
	if len(names) > MAX_BULK:
		frappe.throw(_("Send to at most {0} candidates at a time.").format(MAX_BULK))

	sent, skipped = 0, []
	for name in names:
		try:
			send_candidate_email(name, template=template)
			sent += 1
		except Exception as e:
			skipped.append({"applicant": name, "reason": str(e)[:200]})
	return {"sent": sent, "skipped": skipped}
