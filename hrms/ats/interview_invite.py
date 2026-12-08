"""The invitation email a candidate gets when an interview is scheduled.

Frappe sends nothing by itself when an interview is created (only a reschedule email), and Google
Calendar's own invitation needs the recruiter to have connected a Google Calendar. This sends the
"ATS Interview Invitation" template (editable under Email Template) to the candidate, as the recruiter
when their Gmail is connected, and records it on the candidate's timeline.
"""

import frappe
from frappe import _

TEMPLATE = "ATS Interview Invitation"


def send_invitation(interview, method=None) -> None:
	"""Interview after_insert hook. A failure never stops the interview from being saved."""
	if frappe.flags.in_test or frappe.flags.in_import or frappe.flags.in_migrate:
		return
	if not interview.get("job_applicant"):
		return
	notify_interviewers(interview)
	email_candidate(interview)
	# send the queued mail now (right after this save is committed) instead of waiting for the next
	# scheduler tick, which can be minutes away
	frappe.enqueue("hrms.ats.interview_invite.flush_mail_soon", queue="short", enqueue_after_commit=True)


def flush_mail_soon() -> None:
	"""Background job: Frappe's mail queue leaves out mail younger than 10 seconds (so a save that is
	undone does not send), so wait just past that, then send what is waiting."""
	import time

	from frappe.email.queue import flush

	time.sleep(11)
	flush()


def email_candidate(interview) -> None:
	if not frappe.db.exists("Email Template", TEMPLATE):
		return
	if not frappe.db.get_value("Job Applicant", interview.job_applicant, "email_id"):
		return  # no address to write to

	try:
		from hrms.ats.mail import send_candidate_email

		send_candidate_email(interview.job_applicant, template=TEMPLATE, interview=interview.name, system=True)
		frappe.msgprint(_("The interview invitation was emailed to the candidate."), alert=True, indicator="green")
	except Exception:
		frappe.log_error(title="Interview invitation not sent")
		frappe.msgprint(
			_("The interview was saved, but the invitation email to the candidate could not be sent."),
			indicator="orange",
			alert=True,
		)


def notify_interviewers(interview) -> None:
	"""Tell each interviewer about the interview. Google Calendar does not email the person who made
	the event, and an interviewer is often that person, so the system sends its own message."""
	try:
		recipients = []
		for row in interview.get("interview_details") or []:
			address = row.interviewer
			if address and address not in recipients and frappe.db.get_value("User", address, "enabled"):
				recipients.append(address)
		if not recipients:
			return

		from hrms.ats.mail import pick_sender

		applicant = frappe.db.get_value(
			"Job Applicant", interview.job_applicant, ["applicant_name", "job_title"], as_dict=True
		)
		job = frappe.db.get_value("Job Opening", applicant.job_title, "job_title") if applicant.job_title else ""
		when = (
			f"{frappe.utils.formatdate(interview.scheduled_on)}, "
			f"{frappe.utils.format_time(interview.from_time)} - {frappe.utils.format_time(interview.to_time)}"
		)
		link = frappe.utils.get_url_to_form("Interview", interview.name)
		lines = [
			f"<p>{_('You have been assigned to an interview.')}</p>",
			f"<p><b>{_('Candidate')}:</b> {frappe.utils.escape_html(applicant.applicant_name or interview.job_applicant)}<br>",
			f"<b>{_('Job')}:</b> {frappe.utils.escape_html(job or '')}<br>",
			f"<b>{_('Interview')}:</b> {frappe.utils.escape_html(interview.interview_type or '')}<br>",
			f"<b>{_('When')}:</b> {when}</p>",
			f'<p><a href="{link}">{_("Open the interview")}</a></p>',
		]
		frappe.sendmail(
			recipients=recipients,
			sender=pick_sender(frappe.session.user),
			subject=_("Interview scheduled: {0} - {1}").format(interview.interview_type, applicant.applicant_name),
			message="".join(lines),
			reference_doctype="Interview",
			reference_name=interview.name,
		)
	except Exception:
		frappe.log_error(title="Interview notice to interviewers not sent")
