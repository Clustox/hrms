# Copyright (c) 2026, Clustox and contributors
# See license.txt
"""The page a candidate lands on from the Accept or Decline link in their offer e-mail."""

import frappe
from frappe import _

from hrms.ats.offer_response import ANSWERS, MESSAGES, check_link

no_cache = 1


def get_context(context):
	context.no_cache = 1
	context.no_breadcrumbs = True
	form = frappe.form_dict
	offer, token = form.get("offer") or "", form.get("token") or ""
	answer = form.get("answer") if form.get("answer") in ANSWERS else "accept"
	row, state = check_link(offer, token)

	context.title = _("Your job offer")
	context.state = state
	context.message = MESSAGES.get(state)
	context.offer, context.token, context.answer = offer, token, answer
	context.other_answer = "reject" if answer == "accept" else "accept"
	context.verb = _("accept") if answer == "accept" else _("decline")
	context.applicant_name = row.applicant_name if row else ""
	context.designation = row.designation if row else ""
	context.company = row.company if row else ""
	return context
