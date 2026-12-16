# Copyright (c) 2026, Clustox and contributors
# See license.txt
"""An interviewer who cannot make the slot asks the recruiter to move it, with a reason.

Interviewers are read-only guests, so they do not change the time themselves. The request is kept as a
comment on the interview (the history shows who asked and why) and e-mailed to whoever scheduled it.
The recruiter then uses the normal Reschedule Interview action.
"""

import frappe
from frappe import _

from hrms.ats.email_layout import button, details, layout, paragraph, small


@frappe.whitelist()
def request_reschedule(interview: str, reason: str, preferred_time: str | None = None) -> None:
	doc = frappe.get_doc("Interview", interview)
	doc.check_permission("read")
	if frappe.session.user not in {r.interviewer for r in doc.interview_details}:
		frappe.throw(_("Only an interviewer on this interview can ask to reschedule it."), frappe.PermissionError)
	send_reschedule_request(doc, reason, preferred_time)


def send_reschedule_request(doc, reason: str, preferred_time: str | None = None) -> None:
	"""Record the request on the interview and tell the recruiter. The caller has checked the user is an interviewer on it."""
	reason = (reason or "").strip()
	if not reason:
		frappe.throw(_("Please give a reason for the reschedule request."))
	if doc.docstatus == 2 or doc.status != "Pending":
		frappe.throw(_("Only a pending interview can be rescheduled."))

	preferred_time = (preferred_time or "").strip()
	note = _("Reschedule requested by {0}: {1}").format(frappe.session.user, reason)
	if preferred_time:
		note += " " + _("Preferred time: {0}").format(preferred_time)
	doc.add_comment("Comment", frappe.utils.escape_html(note))

	notify_recruiter(doc, reason, preferred_time)


def recipients_for(doc) -> list[str]:
	"""Whoever scheduled the interview. If that was a system account, the HR Managers."""
	users = [doc.owner] if doc.owner not in ("Administrator", "Guest") else []
	if not users:
		users = frappe.get_all("Has Role", filters={"role": "HR Manager", "parenttype": "User"}, pluck="parent")
	return [u for u in dict.fromkeys(users) if u != frappe.session.user and frappe.db.get_value("User", u, "enabled")]


def notify_recruiter(doc, reason: str, preferred_time: str) -> None:
	recipients = recipients_for(doc)
	if not recipients:
		return
	try:
		from hrms.ats.mail import clock

		esc = frappe.utils.escape_html
		applicant = frappe.db.get_value("Job Applicant", doc.job_applicant, "applicant_name") if doc.job_applicant else ""
		who = frappe.db.get_value("User", frappe.session.user, "full_name") or frappe.session.user
		link = frappe.utils.get_url_to_form("Interview", doc.name)
		rows = [
			(_("Interviewer"), esc(who)),
			(_("Candidate"), esc(applicant or "")),
			(_("Interview"), esc(doc.interview_type or doc.name)),
			(_("Current time"), f"{frappe.utils.formatdate(doc.scheduled_on)}, {clock(doc.from_time)} - {clock(doc.to_time)}"),
			(_("Reason"), esc(reason)),
		]
		if preferred_time:
			rows.append((_("Preferred time"), esc(preferred_time)))
		from hrms.ats.mail import pick_sender

		frappe.sendmail(
			recipients=recipients,
			sender=pick_sender(frappe.session.user),  # the hiring account, like the other ATS e-mails
			subject=_("Reschedule requested: {0} - {1}").format(doc.interview_type or doc.name, applicant or ""),
			message=layout(
				paragraph(_("{0} cannot make this interview and asks for a new time.").format(esc(who)))
				+ details(rows)
				+ paragraph(_("Open the interview and use Actions, Reschedule Interview."))
				+ button(_("Open the interview"), link)
				+ small(_("If the button does not work, copy this link into your browser:") + f"<br>{link}"),
				company="Clustox",
			),
			reference_doctype="Interview",
			reference_name=doc.name,
		)
	except Exception:
		frappe.log_error(title="Reschedule request not sent")
