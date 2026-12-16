# Copyright (c) 2026, Clustox and contributors
# See license.txt
"""The interviewer's tab in the employee portal (/hrms/interviews), instead of the desk.

An interviewer sees only the interviews they are on: who the candidate is, the job, when and where,
the resume, and a form to give feedback or to ask for another time. They see nothing else about the
candidate (no salary, no other candidates) and not each other's feedback.

Every call checks that the signed-in user is an interviewer on that interview, so the portal does not
depend on the desk permissions the interviewer happens to have.
"""

import json

import frappe
from frappe import _
from frappe.utils import getdate, today

from hrms.ats.mail import clock
from hrms.ats.setup import RECOMMENDATIONS

OPEN_STATUSES = ("Pending", "Under Review")


def _my_interview_names(user: str) -> list[str]:
	return frappe.get_all(
		"Interview Detail",
		filters={"parenttype": "Interview", "interviewer": user},
		pluck="parent",
	)


def _interview_for(name: str):
	"""The interview, when the signed-in user is one of its interviewers; otherwise a permission error."""
	user = frappe.session.user
	if not frappe.db.exists("Interview", name) or name not in _my_interview_names(user):
		frappe.throw(_("You are not an interviewer on this interview."), frappe.PermissionError)
	doc = frappe.get_doc("Interview", name)
	if doc.docstatus == 2:
		frappe.throw(_("This interview was cancelled."), frappe.PermissionError)
	return doc


def _resume_source(doc, applicant) -> str | None:
	return doc.resume_link or applicant.get("resume_attachment")


def _is_uploaded_file(url: str | None) -> bool:
	return bool(url) and url.startswith(("/private/files/", "/files/"))


def _resume_for_portal(doc, applicant) -> str | None:
	"""An external link as it is; an uploaded CV goes through download_resume, which checks the interviewer."""
	url = _resume_source(doc, applicant)
	if _is_uploaded_file(url):
		return f"/api/method/hrms.ats.interviewer_portal.download_resume?interview={doc.name}"
	return url


@frappe.whitelist()
def download_resume(interview: str):
	"""Open the candidate's uploaded CV for one of the interview's interviewers.

	The file is private and attached to the Job Applicant, which an interviewer cannot read, so the
	membership check here stands in for the file permission."""
	doc = _interview_for(interview)
	applicant, _job = _applicant_and_job(doc)
	url = _resume_source(doc, applicant)
	if not _is_uploaded_file(url):
		frappe.throw(_("There is no uploaded resume for this interview."), frappe.DoesNotExistError)
	file_name = frappe.db.get_value("File", {"file_url": url})
	if not file_name:
		frappe.throw(_("The resume file was not found."), frappe.DoesNotExistError)
	file_doc = frappe.get_doc("File", file_name)
	frappe.response["filename"] = file_doc.file_name
	frappe.response["filecontent"] = file_doc.get_content()
	frappe.response["type"] = "download"
	frappe.response["display_content_as"] = "inline"


@frappe.whitelist()
def is_interviewer() -> bool:
	"""Whether the portal shows the Interviews tab: the user is on at least one interview."""
	return bool(_my_interview_names(frappe.session.user))


def _summary(doc, applicant, job_title: str, my_result: str | None) -> dict:
	return {
		"name": doc.name,
		"interview_type": doc.interview_type,
		"candidate": applicant.applicant_name or doc.job_applicant,
		"job": job_title,
		"scheduled_on": doc.scheduled_on,
		"from_time": clock(doc.from_time),
		"to_time": clock(doc.to_time),
		"status": doc.status,
		"interview_mode": doc.get("interview_mode") or "Online",
		"my_feedback": my_result,
	}


def _applicant_and_job(doc):
	applicant = frappe.db.get_value(
		"Job Applicant",
		doc.job_applicant,
		["applicant_name", "designation", "job_title", "resume_attachment", "candidate_title", "candidate_employer"],
		as_dict=True,
	) or frappe._dict()
	job_title = frappe.db.get_value("Job Opening", applicant.get("job_title") or doc.job_opening, "job_title") or ""
	return applicant, job_title


def _my_feedback(interview: str, user: str) -> dict | None:
	return frappe.db.get_value(
		"Interview Feedback",
		{"interview": interview, "interviewer": user, "docstatus": 1},
		["name", "result", "feedback", "average_rating"],
		as_dict=True,
	)


@frappe.whitelist()
def get_my_interviews() -> dict:
	"""The signed-in interviewer's interviews: those still to happen (soonest first) and the rest (latest first)."""
	user = frappe.session.user
	upcoming, past = [], []
	for name in _my_interview_names(user):
		doc = frappe.get_doc("Interview", name)
		if doc.docstatus == 2:
			continue
		applicant, job_title = _applicant_and_job(doc)
		mine = _my_feedback(name, user)
		row = _summary(doc, applicant, job_title, mine.result if mine else None)
		(upcoming if doc.status in OPEN_STATUSES else past).append(row)

	upcoming.sort(key=lambda r: (str(r["scheduled_on"]), r["from_time"]))
	past.sort(key=lambda r: (str(r["scheduled_on"]), r["from_time"]), reverse=True)
	return {"upcoming": upcoming, "past": past}


@frappe.whitelist()
def get_my_interview(name: str) -> dict:
	"""One interview for its interviewer: the details, the resume link, the skills to rate and their own feedback."""
	user = frappe.session.user
	doc = _interview_for(name)
	applicant, job_title = _applicant_and_job(doc)
	mine = _my_feedback(name, user)

	skills = frappe.get_all(
		"Expected Skill Set", filters={"parent": doc.interview_type}, pluck="skill", order_by="idx"
	)
	online = (doc.get("interview_mode") or "Online") == "Online"
	data = _summary(doc, applicant, job_title, mine.result if mine else None)
	data.update(
		{
			"designation": applicant.get("designation") or doc.designation,
			"candidate_title": applicant.get("candidate_title"),
			"candidate_employer": applicant.get("candidate_employer"),
			"meeting_link": doc.get("meeting_link") if online else None,
			"location": doc.get("interview_location") if not online else None,
			"resume_url": _resume_for_portal(doc, applicant),
			"skills": skills,
			"my_feedback_text": mine.feedback if mine else None,
			"my_rating": mine.average_rating if mine else None,
			# the stock rule: feedback is given on or after the interview day
			"can_give_feedback": not mine and doc.status in OPEN_STATUSES and getdate(today()) >= getdate(doc.scheduled_on),
			"can_request_reschedule": doc.status == "Pending",
		}
	)
	return data


@frappe.whitelist()
def submit_feedback(interview: str, result: str, feedback: str | None = None, ratings: str | list | None = None) -> str:
	"""Give feedback on an interview: a rating (1 to 5 stars) for each expected skill, a recommendation and a comment.
	The recommendation is stored in the feedback's Result field (Recommend, Reject or Not Recommend)."""
	user = frappe.session.user
	doc = _interview_for(interview)
	if result not in RECOMMENDATIONS:
		frappe.throw(_("Choose a recommendation: {0}.").format(", ".join(RECOMMENDATIONS)))
	if _my_feedback(interview, user):
		frappe.throw(_("You have already given feedback on this interview."))

	if isinstance(ratings, str):
		ratings = json.loads(ratings)
	ratings = ratings or []
	expected = frappe.get_all("Expected Skill Set", filters={"parent": doc.interview_type}, pluck="skill", order_by="idx")
	given = {r.get("skill"): r.get("rating") for r in ratings}
	missing = [skill for skill in expected if not given.get(skill)]
	if missing:
		frappe.throw(_("Rate every skill: {0}").format(", ".join(missing)))

	feedback_doc = frappe.new_doc("Interview Feedback")
	feedback_doc.interview = interview
	feedback_doc.interviewer = user
	feedback_doc.job_applicant = doc.job_applicant
	feedback_doc.interview_type = doc.interview_type
	for skill in expected:
		# the form stores a rating as a fraction of five stars
		feedback_doc.append("skill_assessment", {"skill": skill, "rating": min(max(float(given[skill]), 0), 5) / 5})
	feedback_doc.feedback = (feedback or "").strip()
	feedback_doc.result = result
	feedback_doc.flags.ignore_permissions = True
	feedback_doc.save()
	feedback_doc.submit()
	return feedback_doc.name


@frappe.whitelist()
def request_another_time(interview: str, reason: str, preferred_time: str | None = None) -> None:
	"""Ask the recruiter to move the interview. The same request the desk sends, made from the portal."""
	from hrms.ats.reschedule_request import send_reschedule_request

	doc = _interview_for(interview)
	send_reschedule_request(doc, reason, preferred_time)


def portal_link(user: str, interview: str) -> str:
	"""Where an interviewer opens the interview: the portal for staff with an employee record, the desk otherwise."""
	if frappe.db.exists("Employee", {"user_id": user, "status": "Active"}):
		return frappe.utils.get_url(f"/hrms/interviews/{interview}")
	return frappe.utils.get_url_to_form("Interview", interview)
