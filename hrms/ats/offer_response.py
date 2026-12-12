# Copyright (c) 2026, Clustox and contributors
# See license.txt
"""Candidates answer a job offer from the e-mail, with no login.

When the card moves to Offer Placed the candidate gets the ATS Offer e-mail. It carries two links,
Accept and Decline. A link opens a page that asks the candidate to confirm; confirming sets the
Job Offer to Accepted or Rejected, and the card follows (Offer Accepted / Offer Rejected), exactly
as when HR records the answer by hand.

A link works for one offer only (it holds a random code kept on the offer), for a limited time, and
once: after the offer has been answered, cancelled or has run out, it only explains why.
"""

import hmac
import html

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, formatdate, get_datetime, get_url, now_datetime

LINK_DAYS = 14
AWAITING = "Awaiting Response"
ANSWERS = {"accept": "Accepted", "reject": "Rejected"}
OFFER_PLACED = "Offer Placed"
OFFER_TEMPLATE = "ATS Offer"

MESSAGES = {
	"invalid": _("This link is not valid. Please use the link in your latest e-mail, or contact us."),
	"answered": _("This offer has already been answered. Thank you."),
	"closed": _("This offer is no longer open. Please contact us if you have a question."),
	"expired": _("This link has expired. Please contact us and we will send you a new one."),
}


def awaiting_offer(applicant: str) -> str | None:
	"""The approved offer for this applicant that is waiting for an answer."""
	return frappe.db.get_value(
		"Job Offer", {"job_applicant": applicant, "docstatus": 1, "status": AWAITING}, "name", order_by="creation desc"
	)


def offer_links(applicant: str) -> dict:
	"""The Accept and Decline links for the applicant's open offer, or empty ones. A link that was already
	sent keeps working until it expires, so sending the e-mail again never breaks the earlier one."""
	empty = {"accept_link": "", "reject_link": "", "offer_link_expiry": ""}
	offer = awaiting_offer(applicant)
	if not offer:
		return empty
	token, expires = frappe.db.get_value("Job Offer", offer, ["response_token", "response_expires_on"])
	if not token or not expires or get_datetime(expires) < now_datetime():
		token, expires = frappe.generate_hash(length=32), add_days(now_datetime(), LINK_DAYS)
		frappe.db.set_value("Job Offer", offer, {"response_token": token, "response_expires_on": expires}, update_modified=False)
	base = f"{get_url()}/offer-response?offer={offer}&token={token}"
	return {"accept_link": f"{base}&answer=accept", "reject_link": f"{base}&answer=reject", "offer_link_expiry": formatdate(expires)}


def offer_details(applicant: str) -> dict:
	"""The salary and the terms of the applicant's open offer, for the offer e-mail. Both are empty when
	nothing was entered, and the e-mail then simply leaves them out."""
	offer = awaiting_offer(applicant)
	if not offer:
		return {"offer_salary": "", "offer_terms": []}
	doc = frappe.get_doc("Job Offer", offer)
	salary = ""
	if doc.get("offered_salary"):
		currency = frappe.db.get_value("Company", doc.company, "default_currency") if doc.company else None
		salary = frappe.utils.fmt_money(doc.offered_salary, currency=currency)
	# Frappe has already cleaned what HR typed (it may hold tags and entities): show it as plain text and
	# let the template escape it once
	terms = [
		{"term": row.offer_term, "value": html.unescape(frappe.utils.strip_html_tags(row.value or "")).strip()}
		for row in doc.get("offer_terms") or []
		if row.offer_term
	]
	return {"offer_salary": salary, "offer_terms": terms}


def check_link(offer: str, token: str) -> tuple[dict | None, str]:
	"""The offer a link belongs to and what state the link is in: open, answered, closed, expired or invalid."""
	row = frappe.db.get_value(
		"Job Offer",
		offer or "",
		["name", "docstatus", "status", "response_token", "response_expires_on", "applicant_name", "designation", "company", "job_applicant"],
		as_dict=True,
	)
	if not row or not row.response_token or not token or not hmac.compare_digest(str(row.response_token), str(token)):
		return None, "invalid"
	if row.status in ANSWERS.values():
		return row, "answered"
	if row.docstatus != 1 or row.status != AWAITING:
		return row, "closed"
	if row.response_expires_on and get_datetime(row.response_expires_on) < now_datetime():
		return row, "expired"
	return row, "open"


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=20, seconds=600)
def respond(offer: str, token: str, answer: str) -> dict:
	"""Record the candidate's answer from their e-mail link."""
	if answer not in ANSWERS:
		frappe.throw(MESSAGES["invalid"])
	row, state = check_link(offer, token)
	if state != "open":
		frappe.throw(MESSAGES[state])

	doc = frappe.get_doc("Job Offer", row.name)
	doc.flags.ignore_permissions = True
	doc.status = ANSWERS[answer]
	doc.save()  # the offer's own hook moves the card
	frappe.db.set_value("Job Offer", doc.name, "responded_on", now_datetime(), update_modified=False)
	doc.add_comment("Info", _("The candidate answered from the e-mail link: {0}.").format(doc.status))

	from hrms.ats.notifications import notify

	job = frappe.db.get_value("Job Applicant", doc.job_applicant, "job_title")
	notify(job, _("{0} {1} the job offer").format(doc.applicant_name, _("accepted") if answer == "accept" else _("declined")), "Job Offer", doc.name, include_actor=True)
	return {"status": doc.status}


def enable_offer_email(commit: bool = True) -> None:
	"""after_migrate hook: the Offer Placed stage sends the ATS Offer e-mail, on new jobs (through the
	default template) and on jobs and templates that have no e-mail set for that stage."""
	if not frappe.db.exists("Email Template", OFFER_TEMPLATE):
		return
	for doctype in ("Job Pipeline Stage", "ATS Template Stage"):
		frappe.db.sql(
			f"update `tab{doctype}` set auto_email_template = %s where stage_name = %s and ifnull(auto_email_template, '') = ''",
			(OFFER_TEMPLATE, OFFER_PLACED),
		)
	if commit:
		frappe.db.commit()
