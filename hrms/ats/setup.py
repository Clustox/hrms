"""ATS (applicant tracking) schema that is added on top of existing HRMS/ERPNext doctypes.

Custom fields are applied from `after_migrate`, so they land on fresh installs and on
existing sites alike. `create_custom_fields` is idempotent, which makes re-running safe.
Each ATS feature contributes its own `*_custom_fields()` function below.
"""

import frappe
from frappe import _
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def department_custom_fields() -> dict:
	return {
		"Department": [
			{
				"fieldname": "ats_section",
				"fieldtype": "Section Break",
				"label": _("Recruitment"),
				"insert_after": "disabled",
			},
			{
				"fieldname": "industry",
				"fieldtype": "Data",
				"label": _("Industry"),
				"insert_after": "ats_section",
				"in_list_view": 1,
			},
			{
				"fieldname": "department_location",
				"fieldtype": "Data",
				"label": _("Location"),
				"insert_after": "industry",
				"in_list_view": 1,
			},
			{
				"fieldname": "ats_column_break",
				"fieldtype": "Column Break",
				"insert_after": "department_location",
			},
			{
				"fieldname": "department_owner",
				"fieldtype": "Link",
				"label": _("Department Owner"),
				"options": "User",
				"insert_after": "ats_column_break",
				"in_list_view": 1,
			},
			{
				"fieldname": "department_team",
				"fieldtype": "Table",
				"label": _("Department Team"),
				"options": "ATS Team Member",
				"insert_after": "department_owner",
			},
		]
	}


def job_opening_custom_fields() -> dict:
	return {
		"Job Opening": [
			{
				"fieldname": "ats_section",
				"fieldtype": "Section Break",
				"label": _("Hiring Team"),
				"insert_after": "location",
			},
			{
				"fieldname": "job_owner",
				"fieldtype": "Link",
				"label": _("Job Owner"),
				"options": "User",
				"insert_after": "ats_section",
				"in_list_view": 1,
			},
			{
				"fieldname": "job_team",
				"fieldtype": "Table",
				"label": _("Job Team"),
				"options": "ATS Team Member",
				"insert_after": "job_owner",
			},
			{
				"fieldname": "pipeline_section",
				"fieldtype": "Section Break",
				"label": _("Hiring Pipeline"),
				"insert_after": "job_team",
			},
			{
				"fieldname": "pipeline_template",
				"fieldtype": "Link",
				"label": _("Pipeline Template"),
				"options": "ATS Pipeline Template",
				"description": _("Stages are copied from this template when the job is created."),
				"read_only": 0,  # an older version of this field was read-only; migrate must undo that
				"insert_after": "pipeline_section",
			},
			{
				"fieldname": "pipeline_stages",
				"fieldtype": "Table",
				"label": _("Pipeline Stages"),
				"options": "Job Pipeline Stage",
				"insert_after": "pipeline_template",
			},
			{
				"fieldname": "counters_column_break",
				"fieldtype": "Column Break",
				"insert_after": "pipeline_stages",
			},
			{
				"fieldname": "headcount",
				"fieldtype": "Data",
				"label": _("Headcount"),
				"description": _("Positions - filled, for example 3 - 1."),
				"read_only": 1,
				"no_copy": 1,
				"insert_after": "counters_column_break",
				"in_list_view": 1,
			},
			{
				"fieldname": "hired_count",
				"fieldtype": "Int",
				"label": _("Hired"),
				"read_only": 1,
				"no_copy": 1,
				"insert_after": "headcount",
			},
			{
				"fieldname": "in_pipeline_count",
				"fieldtype": "Int",
				"label": _("In Pipeline"),
				"read_only": 1,
				"no_copy": 1,
				"insert_after": "hired_count",
			},
			{
				"fieldname": "dropped_count",
				"fieldtype": "Int",
				"label": _("Dropped"),
				"read_only": 1,
				"no_copy": 1,
				"insert_after": "in_pipeline_count",
			},
			{
				"fieldname": "salary_negotiable",
				"fieldtype": "Check",
				"label": _("Salary Negotiable"),
				"description": _("Show 'Negotiable' instead of a salary range."),
				"insert_after": "upper_range",
			},
			{
				"fieldname": "salary_display",
				"fieldtype": "Data",
				"label": _("Salary"),
				"description": _("Shows Negotiable when no salary is defined."),
				"read_only": 1,
				"no_copy": 1,
				"insert_after": "salary_negotiable",
				"in_list_view": 1,
				"permlevel": 1,  # the same protection as the salary range: a guest must not read it
			},
		]
	}


def job_applicant_custom_fields() -> dict:
	return {
		"Job Applicant": [
			{
				"fieldname": "candidate",
				"fieldtype": "Link",
				"label": _("Candidate"),
				"options": "Candidate",
				"read_only": 1,
				"no_copy": 1,
				"search_index": 1,
				"insert_after": "email_id",
			},
			{
				"fieldname": "candidate_title",
				"fieldtype": "Data",
				"label": _("Last Job Title"),
				"fetch_from": "candidate.current_title",
				"fetch_if_empty": 1,
				"no_copy": 1,
				"insert_after": "candidate",
			},
			{
				"fieldname": "candidate_employer",
				"fieldtype": "Data",
				"label": _("Last Company"),
				"fetch_from": "candidate.current_employer",
				"fetch_if_empty": 1,
				"no_copy": 1,
				"insert_after": "candidate_title",
			},
			{
				"fieldname": "skills",
				"fieldtype": "Small Text",
				"label": _("Skills"),
				"no_copy": 1,
				"insert_after": "resume_attachment",
			},
			{
				"fieldname": "education",
				"fieldtype": "Text",
				"label": _("Education"),
				"no_copy": 1,
				"insert_after": "skills",
			},
			{
				"fieldname": "work_experience",
				"fieldtype": "Text",
				"label": _("Work Experience"),
				"no_copy": 1,
				"insert_after": "education",
			},
			{
				"fieldname": "pipeline_section",
				"fieldtype": "Section Break",
				"label": _("Pipeline"),
				"insert_after": "applicant_rating",
			},
			{
				"fieldname": "pipeline_stage",
				"fieldtype": "Data",
				"label": _("Pipeline Stage"),
				"search_index": 1,
				"in_standard_filter": 1,
				"insert_after": "pipeline_section",
				"in_list_view": 1,
			},
			{
				"fieldname": "stage_entered_on",
				"fieldtype": "Datetime",
				"label": _("Stage Entered On"),
				"read_only": 1,
				"no_copy": 1,
				"insert_after": "pipeline_stage",
			},
			{
				"fieldname": "stage_entered_date",
				"fieldtype": "Date",
				"label": _("In Stage Since"),
				"description": _("Date only, for the board card. The exact time is in Stage Entered On."),
				"read_only": 1,
				"no_copy": 1,
				"insert_after": "stage_entered_on",
			},
			{
				"fieldname": "applied_on",
				"fieldtype": "Date",
				"label": _("Applied On"),
				"read_only": 1,
				"no_copy": 1,
				"insert_after": "stage_entered_date",
			},
			{
				"fieldname": "pipeline_column_break",
				"fieldtype": "Column Break",
				"insert_after": "stage_entered_on",
			},
			{
				"fieldname": "is_dropped",
				"fieldtype": "Check",
				"label": _("Dropped"),
				"default": "0",
				"search_index": 1,
				"in_standard_filter": 1,
				"no_copy": 1,
				"insert_after": "pipeline_column_break",
			},
			{
				"fieldname": "drop_reason",
				"fieldtype": "Link",
				"label": _("Drop Reason"),
				"options": "Drop Reason",
				"depends_on": "eval:doc.is_dropped",
				"mandatory_depends_on": "eval:doc.is_dropped",
				"no_copy": 1,
				"insert_after": "is_dropped",
				"in_list_view": 1,
			},
			{
				"fieldname": "held_from_stage",
				"fieldtype": "Data",
				"label": _("Held From Stage"),
				"description": _("The stage the candidate was in before On Hold."),
				"read_only": 1,
				"no_copy": 1,
				"insert_after": "pipeline_stage",
			},
			{
				"fieldname": "drop_note",
				"fieldtype": "Small Text",
				"label": _("Drop Note"),
				"depends_on": "eval:doc.is_dropped",
				"no_copy": 1,
				"insert_after": "drop_reason",
			},
			{
				"fieldname": "dropped_at_stage",
				"fieldtype": "Data",
				"label": _("Dropped At Stage"),
				"read_only": 1,
				"depends_on": "eval:doc.is_dropped",
				"no_copy": 1,
				"insert_after": "drop_note",
				"in_list_view": 1,
			},
			{
				"fieldname": "department",
				"fieldtype": "Link",
				"label": _("Department"),
				"options": "Department",
				"fetch_from": "job_title.department",
				"read_only": 1,
				"search_index": 1,
				"in_standard_filter": 1,
				"insert_after": "designation",
			},
			{
				"fieldname": "legacy_id",
				"fieldtype": "Data",
				"label": _("Legacy ID"),
				"description": _("Identifier of this application in the system it was imported from."),
				"read_only": 1,
				"no_copy": 1,
				"search_index": 1,
				"insert_after": "source_name",
			},
		]
	}


LF = chr(10)


def interview_custom_fields() -> dict:
	return {
		"Interview": [
			{
				"fieldname": "candidate_response",
				"fieldtype": "Select",
				"label": _("Candidate Response"),
				"options": chr(10).join(["", "Yes", "No", "Maybe"]),
				"read_only": 1,
				"no_copy": 1,
				"allow_on_submit": 1,
				"insert_after": "job_applicant",
				"description": _("The candidate's answer to the calendar invitation."),
			},
			{
				"fieldname": "interview_mode",
				"fieldtype": "Select",
				"label": _("Interview Mode"),
				"options": LF.join(["Online", "Onsite"]),
				"default": "Online",
				"set_only_once": 1,  # the Meet link and the calendar slot depend on it: reschedule instead
				"in_list_view": 0,
				"insert_after": "to_time",
				"description": _("Online interviews get a Google Meet link. Onsite interviews need a location."),
			},
			{
				"fieldname": "interview_location",
				"fieldtype": "Data",
				"label": _("Location"),
				"depends_on": "eval:doc.interview_mode=='Onsite'",
				"mandatory_depends_on": "eval:doc.interview_mode=='Onsite'",
				"insert_after": "interview_mode",
				"description": _("The office, room or address."),
			},
			{
				"fieldname": "meeting_link",
				"fieldtype": "Data",
				"label": _("Meeting Link"),
				"options": "URL",
				"depends_on": "eval:doc.interview_mode=='Online'",
				"insert_after": "interview_location",
				"description": _("The Google Meet link. It is created automatically when your Google Calendar is connected; otherwise paste a link."),
			},
		]
	}


def job_offer_custom_fields() -> dict:
	return {
		"Job Offer": [
			{
				"fieldname": "offered_salary",
				"fieldtype": "Currency",
				"label": _("Offered Salary"),
				"options": "Company:company:default_currency",
				"no_copy": 1,
				"insert_after": "company",
				"description": _("In the same unit as the approved salary range on the requisition. Needed before the offer goes for approval."),
			},
			{
				"fieldname": "salary_check",
				"fieldtype": "Small Text",
				"label": _("Salary Check"),
				"read_only": 1,
				"no_copy": 1,
				"insert_after": "offered_salary",
				"description": _("Compared with the approved range on the requisition, for the approver."),
			},
			{
				"fieldname": "approval_comment",
				"fieldtype": "Small Text",
				"label": _("Approval Comment"),
				"no_copy": 1,
				"allow_on_submit": 1,
				"insert_after": "offer_date",
				"description": _("The approver's comment. Required when the offer is rejected."),
			},
			# the answer link in the offer e-mail: a random code, when it stops working, and when the candidate answered
			{
				"fieldname": "response_token",
				"fieldtype": "Data",
				"label": _("Answer Link Code"),
				"hidden": 1,
				"read_only": 1,
				"no_copy": 1,
				"allow_on_submit": 1,
			},
			{
				"fieldname": "response_expires_on",
				"fieldtype": "Datetime",
				"label": _("Answer Link Expires On"),
				"read_only": 1,
				"no_copy": 1,
				"allow_on_submit": 1,
				"insert_after": "approval_comment",
			},
			{
				"fieldname": "responded_on",
				"fieldtype": "Datetime",
				"label": _("Candidate Answered On"),
				"read_only": 1,
				"no_copy": 1,
				"allow_on_submit": 1,
				"insert_after": "response_expires_on",
				"description": _("Set when the candidate answers from the link in the offer e-mail."),
			},
		]
	}


def get_ats_custom_fields() -> dict:
	fields: dict[str, list] = {}
	for getter in (department_custom_fields, job_opening_custom_fields, job_applicant_custom_fields, interview_custom_fields, job_offer_custom_fields):
		for doctype, items in getter().items():
			fields.setdefault(doctype, []).extend(items)
	return fields


def apply_custom_fields(commit: bool = True):
	"""after_migrate hook: create/update every ATS custom field."""
	create_custom_fields(get_ats_custom_fields(), ignore_validate=True)
	ensure_indexes()
	ensure_applicants_ignore_employee_permission()
	if commit:
		frappe.db.commit()  # keep our changes even if a later after_migrate hook fails
	frappe.clear_cache()


def ensure_applicants_ignore_employee_permission():
	"""Saving an Employee linked to a user limits that user to their own Employee record. Job Applicant's
	Source Name (the referring employee) links to Employee, so HR and recruiters who are also employees
	lost every applicant whose source is another employee. Their access to applicants is decided by role
	and by the ATS record rules, not by which employee referred the candidate."""
	frappe.make_property_setter(
		{
			"doctype": "Job Applicant",
			"doctype_or_field": "DocField",
			"fieldname": "source_name",
			"property": "ignore_user_permissions",
			"value": "1",
			"property_type": "Check",
		},
		is_system_generated=False,
	)


def ensure_indexes():
	"""Composite index that serves the pipeline board: one job, one stage, not dropped."""
	frappe.db.add_index("Job Applicant", ["job_title", "pipeline_stage", "is_dropped"], "ats_job_stage_dropped")


def seed_defaults(commit: bool = True):
	"""after_migrate hook: create the default pipeline template if it is missing."""
	from hrms.ats.pipeline import DEFAULT_TEMPLATE_NAME, default_stage_rows

	if frappe.db.exists("ATS Pipeline Template", DEFAULT_TEMPLATE_NAME):
		return

	template = frappe.get_doc(
		{
			"doctype": "ATS Pipeline Template",
			"template_name": DEFAULT_TEMPLATE_NAME,
			"description": "Standard hiring flow with technical screening, interviews and offer.",
			"stages": default_stage_rows(),
		}
	)
	template.insert(ignore_permissions=True)
	if commit:
		frappe.db.commit()


DEFAULT_DROP_REASONS = [
	"Above budget",
	"Accepted another offer",
	"Cultural fit",
	"Did not attend the interview",
	"Not available",
	"Not Qualified",
	"Overqualified",
	"Reference check failed",
	"Rejected the offer",
	"Technical test failed",
	"Unresponsive",
	"Other",
]
# kept for candidates moved in by the upgrade of old data; not offered as a choice in the list
SYSTEM_DROP_REASONS = ["Rejected before pipeline stages existed"]
# the first starting list; removed on upgrade when no candidate uses them
REPLACED_DROP_REASONS = [
	"Not a fit for the role",
	"Salary expectation too high",
	"Candidate withdrew",
	"No response from candidate",
	"Position filled",
	"Failed technical assessment",
	"Duplicate application",
	"Rejected by recruiter",
]


def seed_drop_reasons(commit: bool = True):
	"""after_migrate hook: create the standard drop reasons that are missing, and remove the
	first starting list's reasons that no candidate uses."""
	for reason in [*DEFAULT_DROP_REASONS, *SYSTEM_DROP_REASONS]:
		if not frappe.db.exists("Drop Reason", reason):
			frappe.get_doc({"doctype": "Drop Reason", "reason": reason}).insert(ignore_permissions=True)
	for reason in REPLACED_DROP_REASONS:
		if frappe.db.exists("Drop Reason", reason) and not frappe.db.exists("Job Applicant", {"drop_reason": reason}):
			frappe.delete_doc("Drop Reason", reason, ignore_permissions=True, force=True)
	if commit:
		frappe.db.commit()


CHANGE_HISTORY_DOCTYPES = ("Job Opening", "Job Applicant", "Job Offer")


def enable_change_history(commit: bool = True):
	"""after_migrate hook: keep a version history for recruitment records (off by default).

	Done with property setters, so the standard doctypes are not edited.
	"""
	for doctype in CHANGE_HISTORY_DOCTYPES:
		frappe.make_property_setter(
			{
				"doctype": doctype,
				"doctype_or_field": "DocType",
				"property": "track_changes",
				"value": "1",
				"property_type": "Check",
			},
			is_system_generated=False,
		)
	if commit:
		frappe.db.commit()
	frappe.clear_cache()


RECOMMENDATIONS = ("Recommend", "Reject", "Not Recommend")
OLD_RESULT_TO_RECOMMENDATION = {"Cleared": "Recommend", "Rejected": "Reject"}


def set_feedback_recommendations(commit: bool = True):
	"""after_migrate hook: an interviewer's feedback ends in Recommend, Reject or Not Recommend (the
	standard form only has Cleared / Rejected). A property setter, so the standard doctype is not edited;
	feedback already given keeps its meaning (Cleared -> Recommend, Rejected -> Reject).

	The interview's own status (Cleared / Rejected) is a separate field and is not changed.
	"""
	frappe.make_property_setter(
		{
			"doctype": "Interview Feedback",
			"doctype_or_field": "DocField",
			"fieldname": "result",
			"property": "options",
			"value": "\n" + "\n".join(RECOMMENDATIONS),
			"property_type": "Text",
		},
		is_system_generated=False,
	)
	frappe.make_property_setter(
		{
			"doctype": "Interview Feedback",
			"doctype_or_field": "DocField",
			"fieldname": "result",
			"property": "label",
			"value": "Recommendation",
			"property_type": "Data",
		},
		is_system_generated=False,
	)
	for old, new in OLD_RESULT_TO_RECOMMENDATION.items():
		frappe.db.sql("update `tabInterview Feedback` set result = %s where result = %s", (new, old))
	if commit:
		frappe.db.commit()
	frappe.clear_cache(doctype="Interview Feedback")


# Standard Job Opening fields the ATS Jobs list also shows (salary range and location)
LIST_COLUMN_FIELDS = {"Job Opening": ("location",)}
# Standard Job Opening columns taken off the list; the salary range is one Salary column instead
LIST_COLUMN_HIDDEN = {"Job Opening": ("designation", "company", "employment_type", "publish", "lower_range", "upper_range", "description")}


DEFAULT_VIEWS = {"Job Applicant": "Kanban"}


def set_default_views(commit: bool = True):
	"""after_migrate hook: opening Job Applicant from the menu lands on the Kanban board, not the list.

	A property setter on the doctype's Default View. Re-routing is not forced, so the list stays
	reachable (the job's Dropped Candidates button opens it)."""
	for doctype, view in DEFAULT_VIEWS.items():
		frappe.make_property_setter(
			{
				"doctype": doctype,
				"doctype_or_field": "DocType",
				"property": "default_view",
				"value": view,
				"property_type": "Select",
			},
			is_system_generated=False,
		)
	if commit:
		frappe.db.commit()
	frappe.clear_cache()


def set_list_columns(commit: bool = True):
	"""after_migrate hook: show location as a column and take the noisy standard columns off of the Job Opening list.

	A property setter, so the standard doctype is not edited. The Department and the other
	Job Opening columns come from the custom field definitions above."""
	for columns, value in ((LIST_COLUMN_FIELDS, "1"), (LIST_COLUMN_HIDDEN, "0")):
		for doctype, fieldnames in columns.items():
			for fieldname in fieldnames:
				frappe.make_property_setter(
					{
						"doctype": doctype,
						"doctype_or_field": "DocField",
						"fieldname": fieldname,
						"property": "in_list_view",
						"value": value,
						"property_type": "Check",
					},
					is_system_generated=False,
				)
	set_job_list_view_settings()
	if commit:
		frappe.db.commit()
	frappe.clear_cache()


JOB_LIST_COLUMNS = [
	("job_title", "Job Title", 200),
	("status_field", "Status", None),
	("department", "Department", None),
	("location", "Location", None),
	("headcount", "Headcount", None),
	("job_owner", "Job Owner", None),
	("salary_display", "Salary", 270),
]


def set_job_list_view_settings():
	"""The Jobs list columns. A saved List View Settings record overrides the in-list-view flags,
	so it is set here too (position, department, location, headcount, owner, salary, status)."""
	import json

	columns = []
	for fieldname, label, width in JOB_LIST_COLUMNS:
		column = {"fieldname": fieldname, "label": label}
		if width:
			column["width"] = width
		columns.append(column)
	fields = json.dumps(columns)
	if frappe.db.exists("List View Settings", "Job Opening"):
		doc = frappe.get_doc("List View Settings", "Job Opening")
		doc.fields = fields
		doc.save(ignore_permissions=True)
	else:
		# A dict-built doc keeps its name but isn't flagged local, so is_new() is
		# False and save() would try to load a row that doesn't exist yet. Insert it.
		frappe.get_doc({"doctype": "List View Settings", "name": "Job Opening", "fields": fields}).insert(
			ignore_permissions=True
		)
