# Copyright (c) 2026, Clustox and contributors
# See license.txt
"""Job Offer approval: a recruiter drafts the offer and sends it for approval, and only the
System Manager approves or rejects it. A rejection needs a reason; the recruiter revises the
offer and sends it again. An approved offer is a submitted one.

Everything here is stock Frappe configuration (a Workflow and two Notifications) written by
an idempotent after_migrate hook, plus one validation for the rejection reason.
"""

import frappe
from frappe import _

DOCTYPE = "Job Offer"
WORKFLOW_NAME = "Job Offer Approval"
STATE_FIELD = "workflow_state"

APPROVER = "System Manager"
DRAFTERS = ["ATS Recruiter", "HR User", "HR Manager"]
# who may change the offer once it is approved: record the candidate's answer (Accepted / Rejected)
AFTER_APPROVAL = [APPROVER, "HR Manager", "HR User", "ATS Recruiter"]

DRAFT, PENDING, APPROVED, REJECTED, CANCELLED = "Draft", "Pending Approval", "Approved", "Rejected", "Cancelled"

# (state, doc_status, who may edit it, style). A state repeats once per role. While an offer is
# pending only the approver may edit it, so the rejection reason can be written there.
STATES = [
	*[(DRAFT, "0", role, "") for role in DRAFTERS],
	(PENDING, "0", APPROVER, "Warning"),
	*[(APPROVED, "1", role, "Success") for role in AFTER_APPROVAL],
	*[(REJECTED, "0", role, "Danger") for role in DRAFTERS],
	(CANCELLED, "2", APPROVER, "Danger"),
]

# (state, action, next state, role allowed)
TRANSITIONS = [
	*[(DRAFT, "Send for Approval", PENDING, role) for role in DRAFTERS],
	(PENDING, "Approve", APPROVED, APPROVER),
	(PENDING, "Reject", REJECTED, APPROVER),
	*[(REJECTED, "Revise", DRAFT, role) for role in DRAFTERS],
	(APPROVED, "Cancel", CANCELLED, APPROVER),
	(APPROVED, "Cancel", CANCELLED, "HR Manager"),
]

PENDING_MESSAGE = """<p>Job Offer <b>{{ doc.name }}</b> for <b>{{ doc.applicant_name }}</b> ({{ doc.designation }}) is waiting for your decision.</p>
<p><a href="{{ frappe.utils.get_url_to_form(doc.doctype, doc.name) }}">Open the offer</a></p>"""

DECISION_MESSAGE = """<p>Job Offer <b>{{ doc.name }}</b> for <b>{{ doc.applicant_name }}</b> was <b>{{ doc.workflow_state }}</b>.</p>
{% if doc.approval_comment %}<p>{{ doc.approval_comment }}</p>{% endif %}
<p><a href="{{ frappe.utils.get_url_to_form(doc.doctype, doc.name) }}">Open the offer</a></p>"""


def setup_offer_approval(commit: bool = True) -> None:
	"""after_migrate hook: the workflow, its two notifications, and a state for older offers."""
	if not frappe.db.exists("DocType", DOCTYPE):
		return
	_ensure_states_and_actions()
	_create_workflow()
	_create_notifications()
	_backfill_states()
	if commit:
		frappe.db.commit()
	frappe.clear_cache(doctype=DOCTYPE)


def _ensure_states_and_actions() -> None:
	for state, _doc_status, _role, style in STATES:
		if not frappe.db.exists("Workflow State", state):
			frappe.get_doc({"doctype": "Workflow State", "workflow_state_name": state, "style": style}).insert(
				ignore_permissions=True
			)
	for _state, action, *_rest in TRANSITIONS:
		if not frappe.db.exists("Workflow Action Master", action):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": action}).insert(
				ignore_permissions=True
			)


def _create_workflow() -> None:
	wf = frappe.get_doc("Workflow", WORKFLOW_NAME) if frappe.db.exists("Workflow", WORKFLOW_NAME) else frappe.new_doc("Workflow")
	wf.workflow_name = WORKFLOW_NAME
	wf.document_type = DOCTYPE
	wf.is_active = 1
	wf.override_status = 0
	wf.send_email_alert = 0
	wf.workflow_state_field = STATE_FIELD  # the offer's own Status (Accepted / Rejected ...) is left alone
	wf.set("states", [])
	wf.set("transitions", [])
	for state, doc_status, role, _style in STATES:
		wf.append("states", {"state": state, "doc_status": doc_status, "allow_edit": role})
	for state, action, next_state, role in TRANSITIONS:
		# the person who drafted may also decide: self approval is allowed, as for requisitions
		wf.append(
			"transitions",
			{"state": state, "action": action, "next_state": next_state, "allowed": role, "allow_self_approval": 1},
		)
	wf.flags.ignore_permissions = True
	wf.save()


def _create_notifications() -> None:
	_upsert_notification(
		"Job Offer Pending Approval",
		{
			"subject": "Job Offer {{ doc.name }} for {{ doc.applicant_name }} needs your approval",
			"message": PENDING_MESSAGE,
			"condition": f'doc.{STATE_FIELD} == "{PENDING}"',
			"recipients": [{"receiver_by_role": APPROVER}],
		},
	)
	_upsert_notification(
		"Job Offer Decided",
		{
			"subject": "Job Offer {{ doc.name }}: {{ doc.workflow_state }}",
			"message": DECISION_MESSAGE,
			"condition": f'doc.{STATE_FIELD} in ("{APPROVED}", "{REJECTED}")',
			"recipients": [{"receiver_by_document_field": "owner"}],
		},
	)


def _upsert_notification(name: str, values: dict) -> None:
	existing = frappe.get_doc("Notification", name) if frappe.db.exists("Notification", name) else None
	doc = existing or frappe.new_doc("Notification")
	# a site may add its own sender account and CC rows: keep them when this runs again
	keep_sender = (doc.sender, doc.sender_email) if existing else (None, None)
	keep_cc = [{"cc": r.cc, "condition": r.condition} for r in doc.recipients if r.cc] if existing else []
	doc.update(
		{
			"name": name,
			"document_type": DOCTYPE,
			"channel": "Email",
			"send_system_notification": 1,
			"enabled": 1,
			"event": "Value Change",
			"value_changed": STATE_FIELD,
			**values,
		}
	)
	doc.sender, doc.sender_email = keep_sender
	for row in keep_cc:
		doc.append("recipients", row)
	doc.flags.ignore_permissions = True
	doc.save()


def _backfill_states() -> None:
	"""Offers made before the workflow have no state: a saved one is a Draft, a submitted one counts as
	Approved (it was submitted), a cancelled one is Cancelled."""
	if not frappe.db.has_column(DOCTYPE, STATE_FIELD):
		return
	for doc_status, state in ((0, DRAFT), (1, APPROVED), (2, CANCELLED)):
		frappe.db.sql(
			f"update `tab{DOCTYPE}` set `{STATE_FIELD}` = %s where docstatus = %s and ifnull(`{STATE_FIELD}`, '') = ''",
			(state, doc_status),
		)


def require_approval_to_submit(doc, method=None) -> None:
	"""Job Offer before_submit hook: an offer is submitted by approving it, never directly. Approving
	sets the state to Approved first, so anything else reaching submit skipped the approval. Off while
	tests run, because the standard test helpers submit offers directly."""
	if frappe.flags.in_test or doc.get(STATE_FIELD) == APPROVED:
		return
	frappe.throw(_("A Job Offer is submitted by getting it approved. Use Send for Approval."), title=_("Approval required"))


def approved_range(doc) -> tuple[float, float] | None:
	"""The salary range the System Manager approved on the requisition behind this offer's job."""
	job = frappe.db.get_value("Job Applicant", doc.job_applicant, "job_title") if doc.get("job_applicant") else None
	requisition = frappe.db.get_value("Job Opening", job, "job_requisition") if job else None
	if not requisition:
		return None
	lower, upper = frappe.db.get_value("Job Requisition", requisition, ["approved_salary_lower", "approved_salary_upper"]) or (0, 0)
	return (lower or 0, upper or 0) if (lower or upper) else None


def salary_position(doc) -> str:
	"""How the offered salary compares with the approved range: none, no_range, above, below or within."""
	offered = doc.get("offered_salary") or 0
	if not offered:
		return "none"
	approved = approved_range(doc)
	if not approved:
		return "no_range"
	lower, upper = approved
	if upper and offered > upper:
		return "above"
	if lower and offered < lower:
		return "below"
	return "within"


def salary_check_text(doc) -> str:
	"""One sentence for the approver: how the offered salary compares with the approved range."""
	position = salary_position(doc)
	if position == "none":
		return ""
	if position == "no_range":
		return _("There is no approved salary range to compare with.")
	lower, upper = approved_range(doc)
	currency = frappe.db.get_value("Company", doc.get("company"), "default_currency") if doc.get("company") else None
	shown = _("{0} to {1}").format(frappe.utils.fmt_money(lower, currency=currency), frappe.utils.fmt_money(upper, currency=currency))
	return {
		"above": _("Above the approved range ({0})."),
		"below": _("Below the approved range ({0})."),
		"within": _("Within the approved range ({0})."),
	}[position].format(shown)


def check_salary(doc, method=None) -> None:
	"""Job Offer validate hook: the offer needs a salary before it goes for approval, and the approver is
	told how it compares with the approved range. Going over the range is a warning, not a block: the
	System Manager decides."""
	if doc.get(STATE_FIELD) == PENDING and not doc.get("offered_salary"):
		frappe.throw(_("Enter the offered salary before sending the offer for approval."))
	doc.salary_check = salary_check_text(doc)
	if salary_position(doc) == "above":
		frappe.msgprint(doc.salary_check, title=_("Salary above the approved range"), indicator="orange", alert=True)


def validate_rejection(doc, method=None) -> None:
	"""Job Offer validate hook: a rejection says why, so the recruiter knows what to change."""
	if doc.get(STATE_FIELD) == REJECTED and not (doc.get("approval_comment") or "").strip():
		frappe.throw(_("Write the reason for rejecting this offer in the Approval Comment field first."))
