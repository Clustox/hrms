"""The invitation email a candidate gets when an interview is scheduled.

Frappe sends nothing by itself when an interview is created (only a reschedule email), and Google
Calendar's own invitation needs the recruiter to have connected a Google Calendar. This sends the
"ATS Interview Invitation" template (editable under Email Template) to the candidate, as the recruiter
when their Gmail is connected, and records it on the candidate's timeline.
"""

import frappe
from frappe import _

from hrms.ats.email_layout import button, buttons, details, layout, paragraph, small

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

		from hrms.ats.mail import clock, pick_sender

		applicant = frappe.db.get_value(
			"Job Applicant", interview.job_applicant, ["applicant_name", "job_title"], as_dict=True
		)
		job_row = frappe.db.get_value("Job Opening", applicant.job_title, ["job_title", "company"], as_dict=True) if applicant.job_title else None
		job = job_row.job_title if job_row else ""
		company = frappe.utils.escape_html((job_row.company if job_row else "") or "")
		when = (
			f"{frappe.utils.formatdate(interview.scheduled_on)}, "
			f"{clock(interview.from_time)} - {clock(interview.to_time)}"
		)
		online = (interview.get("interview_mode") or "Online") == "Online"
		meeting = frappe.utils.escape_html(interview.get("meeting_link") or "") if online else ""
		from hrms.ats.interviewer_portal import portal_link

		def message_for(link: str) -> str:
			return layout(
				paragraph(_("You have been assigned to an interview."))
				+ details(
					[
						(_("Candidate"), frappe.utils.escape_html(applicant.applicant_name or interview.job_applicant)),
						(_("Job"), frappe.utils.escape_html(job or "")),
						(_("Interview"), frappe.utils.escape_html(interview.interview_type or "")),
						(_("When"), when),
						(_("Format"), _("Online") if online else _("Onsite")),
					]
					+ ([(_("Location"), frappe.utils.escape_html(interview.get("interview_location")))] if not online and interview.get("interview_location") else [])
				)
				+ (buttons(button(_("Join the meeting"), meeting), button(_("Open the interview"), link, primary=False)) if meeting else buttons(button(_("Open the interview"), link)))
				+ small(_("If the button does not work, copy this link into your browser:") + f"<br>{link}"),
				company=company or "Clustox",
			)

		# each interviewer gets the link that suits them: the portal tab for staff, the desk form otherwise
		for recipient in recipients:
			frappe.sendmail(
				recipients=[recipient],
				sender=pick_sender(frappe.session.user),
				subject=_("Interview scheduled: {0} - {1}").format(interview.interview_type, applicant.applicant_name),
				message=message_for(portal_link(recipient, interview.name)),
				reference_doctype="Interview",
				reference_name=interview.name,
			)
	except Exception:
		frappe.log_error(title="Interview notice to interviewers not sent")
