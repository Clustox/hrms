# Copyright (c) 2026, Clustox and contributors
# See license.txt
"""Interviewers outside HR get access automatically.

Assigning someone as an interviewer shares the interview's job with them (a Job Guest Access
record, no salary and no stage moves). When they have no open interview left on that job, the
access made here ends. Access an administrator gave by hand is never touched. HR staff already
have their own roles and are skipped.
"""

import frappe
from frappe.utils import now_datetime

from hrms.ats.roles import STAFF_ROLES

OPEN_STATUSES = ("Pending", "Under Review")


def _interviewers(doc) -> set[str]:
	return {row.interviewer for row in (doc.get("interview_details") or []) if row.interviewer}


def _needs_no_grant(user: str) -> bool:
	"""HR staff keep their own roles. The Administrator and Guest never get access records."""
	if user in ("Administrator", "Guest") or not frappe.db.get_value("User", user, "enabled"):
		return True
	return bool(set(STAFF_ROLES) & set(frappe.get_roles(user)))


def own_feedback_only(doc, method=None) -> None:
	"""Interview Feedback validate hook: an interviewer from outside HR writes feedback under their own
	name only. HR staff may still write it on behalf of an interviewer."""
	from hrms.ats.permissions import is_restricted_guest

	if is_restricted_guest() and doc.interviewer != frappe.session.user:
		frappe.throw(
			frappe._("You can only give feedback as yourself ({0}).").format(frappe.session.user),
			frappe.PermissionError,
		)


def has_open_interview(user: str, job: str, ignore: str | None = None) -> bool:
	return bool(
		frappe.db.sql(
			"""select 1 from `tabInterview` i
			join `tabInterview Detail` d on d.parent = i.name and d.parenttype = 'Interview'
			where d.interviewer = %s and i.job_opening = %s and i.docstatus < 2
			and i.status in %s and i.name != %s limit 1""",
			(user, job, OPEN_STATUSES, ignore or ""),
		)
	)


def sync_interviewer(user: str, job: str, ignore: str | None = None) -> None:
	"""Give the user access to the job while they have an open interview on it, and take away the access
	made here when they have none."""
	if _needs_no_grant(user):
		return
	wanted = has_open_interview(user, job, ignore)
	active = frappe.db.get_value(
		"Job Guest Access", {"user": user, "job_opening": job, "revoked_on": ["is", "not set"]}, ["name", "auto_granted"], as_dict=True
	)
	if wanted and not active:
		_grant(user, job)
	elif active and not wanted and active.auto_granted:
		doc = frappe.get_doc("Job Guest Access", active.name)
		doc.revoked_on, doc.revoked_by = now_datetime(), frappe.session.user
		doc.flags.ignore_permissions = doc.flags.auto_grant = True
		doc.save()


def _grant(user: str, job: str) -> None:
	previous = frappe.db.get_value("Job Guest Access", {"user": user, "job_opening": job}, "name", order_by="creation desc")
	values = {"can_move_stages": 0, "can_view_salary": 0, "expires_on": None, "revoked_on": None, "revoked_by": None, "auto_granted": 1}
	if previous:  # an old, revoked grant is brought back with no extra rights
		doc = frappe.get_doc("Job Guest Access", previous)
		doc.update(values)
	else:
		doc = frappe.get_doc({"doctype": "Job Guest Access", "user": user, "job_opening": job, **values})
	doc.flags.ignore_permissions = doc.flags.auto_grant = True
	doc.save()


def sync_interviewer_access(doc, method=None) -> None:
	"""Interview hook (saved, cancelled, deleted): bring the access of everyone on the interview, and of
	anyone just taken off it, in line with their open interviews."""
	job = doc.get("job_opening")
	if not job:
		return
	users = _interviewers(doc)
	before = doc.get_doc_before_save() if not doc.is_new() else None
	if before:
		users |= _interviewers(before)
	leaving = method == "on_trash" or doc.get("docstatus") == 2
	for user in users:
		sync_interviewer(user, job, ignore=doc.name if leaving else None)
