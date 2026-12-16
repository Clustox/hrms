import frappe


def execute():
	"""Interviews scheduled before the uploaded CV was used as the resume link have none: fill them in from the candidate.
	Idempotent: only interviews with no resume link are touched."""
	for row in frappe.db.sql(
		"""select i.name, a.resume_attachment
		from `tabInterview` i join `tabJob Applicant` a on a.name = i.job_applicant
		where ifnull(i.resume_link, '') = '' and ifnull(a.resume_link, '') = '' and ifnull(a.resume_attachment, '') != ''""",
		as_dict=True,
	):
		frappe.db.set_value(
			"Interview", row.name, "resume_link", frappe.utils.get_url(row.resume_attachment), update_modified=False
		)
