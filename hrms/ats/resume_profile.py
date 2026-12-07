"""Candidate profile from a resume, and a standard-format resume (PDF) from the profile.

Auto-fill reads the resume's own headings (Education, Experience, Skills) and its first lines. It
is rule based, not AI: it is right for ordinary resumes and a recruiter is expected to check and
correct the fields. It only ever fills fields that are empty, unless asked to overwrite.
"""

import re

import frappe
from frappe import _
from frappe.utils import escape_html, validate_phone_number

HEADINGS = {
	"education": ("education", "academic background", "academics", "qualifications", "education and training"),
	"work_history": (
		"experience",
		"work experience",
		"professional experience",
		"employment history",
		"work history",
		"employment",
		"career history",
	),
	"skills": (
		"skills",
		"technical skills",
		"core technical skills",
		"key skills",
		"core skills",
		"core competencies",
		"skills summary",
		"skills and tools",
	),
	"other": (
		"summary",
		"profile",
		"professional summary",
		"objective",
		"projects",
		"project",
		"selected project",
		"selected projects",
		"key projects",
		"personal projects",
		"academic projects",
		"technical projects",
		"project highlights",
		"project experience",
		"project work",
		"open source",
		"open source contributions",
		"hobbies",
		"hobbies and interests",
		"declaration",
		"training",
		"trainings",
		"workshops",
		"volunteering",
		"volunteer experience",
		"extracurricular activities",
		"strengths",
		"memberships",
		"certification",
		"licenses",
		"licenses and certifications",
		"honors",
		"honors and awards",
		"accomplishments",
		"certifications",
		"professional certifications",
		"certificates",
		"ai agents productivity tools",
		"tools",
		"tools and technologies",
		"additional information",
		"additional details",
		"languages",
		"interests",
		"references",
		"achievements",
		"awards",
		"courses",
		"publications",
		"about me",
		"personal details",
		"personal information",
		"contact",
	),
}
PROJECT_HEADING = re.compile(r"^(?:[a-z]+ ){0,3}projects?$")
HEADING_LOOKUP = {name: section for section, names in HEADINGS.items() for name in names}
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
# PDF text often puts a space around the @ ("name @gmail.com"); accept it and close it up
LOOSE_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+[ 	]*@[ 	]*[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(\+?\d[\d\s().\-]{7,}\d)")
BULLETS = "•●▪◦‣⁃*-–·"
MAX_SECTION_CHARS = 3000
MAX_SKILLS = 60


def heading_of(line: str) -> str | None:
	key = " ".join(re.sub(r"[^a-z ]", "", line.lower()).split())
	if 0 < len(line) <= 40 and key in HEADING_LOOKUP:
		return HEADING_LOOKUP[key]
	# "Major Projects", "Freelance Projects", "Selected Project": a short line that ends in project(s).
	# "Project Manager" does not end that way, so a job title is not taken for a heading.
	if 0 < len(line) <= 40 and PROJECT_HEADING.match(key):
		return "other"
	return None


def split_sections(lines: list[str]) -> tuple[list[str], dict[str, list[str]]]:
	"""The lines before the first heading, and the lines under each heading."""
	top: list[str] = []
	sections: dict[str, list[str]] = {}
	current = None
	for line in lines:
		section = heading_of(line)
		if section:
			current = section
			sections.setdefault(current, [])
			continue
		(sections[current] if current else top).append(line)
	return top, sections


def clean(line: str) -> str:
	return line.strip().lstrip(BULLETS + " \t").strip()


def find_name(top: list[str]) -> str | None:
	for line in top[:6]:
		text = clean(line)
		if not text or EMAIL.search(text) or PHONE.search(text) or "http" in text.lower() or "linkedin" in text.lower():
			continue
		words = text.split()
		if 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Za-z][A-Za-z.'\-]*", w) for w in words):
			return " ".join(w.capitalize() if w.isupper() else w for w in words)
	return None


def find_email(text: str) -> str | None:
	match = EMAIL.search(text) or LOOSE_EMAIL.search(text)
	return re.sub(r"\s+", "", match.group(0)) if match else None


def find_phone(text: str) -> str | None:
	for match in PHONE.finditer(text):
		value = match.group(1).strip()
		if 9 <= len(re.sub(r"\D", "", value)) <= 15:
			return value
	return None


SKILL_SEPARATORS = ",;|•●·"


def split_skills(line: str) -> list[str]:
	"""Split on commas and the like, but not inside brackets: 'AWS (EC2, S3, RDS), Docker'."""
	items, depth, current = [], 0, ""
	for char in line:
		if char in "([":
			depth += 1
		elif char in ")]":
			depth = max(0, depth - 1)
		if char in SKILL_SEPARATORS and depth == 0:
			items.append(current)
			current = ""
		else:
			current += char
	items.append(current)
	return items


def find_skills(lines: list[str]) -> str:
	skills: list[str] = []
	lines = [line for line in lines if clean(line)]
	for index, line in enumerate(lines):
		text = clean(line)
		following = clean(lines[index + 1]) if index + 1 < len(lines) else ""
		# a line with no separator that sits above a list is a group label ("Frontend Development")
		if not any(char in text for char in SKILL_SEPARATORS) and any(char in following for char in SKILL_SEPARATORS):
			continue
		for item in split_skills(text):
			item = clean(item).strip(" .:")
			if item and len(item) <= 40 and item.lower() not in (s.lower() for s in skills):
				skills.append(item)
	return ", ".join(skills[:MAX_SKILLS])


def lines_text(lines: list[str]) -> str:
	return "\n".join(clean(line) for line in lines if clean(line))[:MAX_SECTION_CHARS]


DATES = re.compile(r"[\(\[]?\s*\b(?:19|20)\d{2}\b.*$|[\(\[]?\s*(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{4}.*$", re.I)


def find_last_job(lines: list[str]) -> tuple[str | None, str | None]:
	"""Job title and company of the first (most recent) entry of the work history, when it is written as
	'Title, Company (dates)', 'Title at Company', 'Title - Company' or 'Title | Company'."""
	entries = [clean(line) for line in lines if clean(line)]
	if not entries:
		return None, None
	text = DATES.sub("", entries[0]).strip(" ,-|–—:")
	parts = re.split(r"\s+at\s+|\s*[,|]\s*|\s+[-–—]\s+", text, maxsplit=1, flags=re.I)
	if len(parts) == 2 and all(0 < len(part.strip()) <= 80 for part in parts):
		# the company is what comes before a location: "Company, City"
		company = re.split(r"\s*[,|]\s*", parts[1].strip())[0]
		return parts[0].strip(), company
	# title on one line, dates on the next, company on the third
	date_line = re.sub(r"[^a-z]", "", DATES.sub("", entries[1].lower()) if len(entries) > 1 else "x")
	if len(entries) >= 3 and (not date_line or date_line in ("present", "current", "now")) and len(text) <= 80:
		company = re.split(r"\s*[|,]\s*|\s+[-–—]\s+", entries[2])[0].strip()
		if 0 < len(company) <= 80:
			return text, company
	return None, None


def parse_resume(raw_text: str) -> dict:
	"""Name, email, phone, skills, education and work history found in a resume's text."""
	lines = [line.rstrip() for line in (raw_text or "").splitlines()]
	lines = [line for line in lines if line.strip()]
	top, sections = split_sections(lines)
	email = find_email(raw_text or "")
	last_title, last_company = find_last_job(sections.get("work_history", []))
	profile = {
		"full_name": find_name(top),
		"email": email,
		"phone": find_phone("\n".join(lines[:15])),
		"skills": find_skills(sections.get("skills", [])),
		"education": lines_text(sections.get("education", [])),
		"work_history": lines_text(sections.get("work_history", [])),
		"current_title": last_title,
		"current_employer": last_company,
	}
	return {key: value for key, value in profile.items() if value}


PROFILE_FIELDS = ("phone", "skills", "education", "work_history", "current_title", "current_employer")


def fill_profile_from_text(candidate: str, raw_text: str, overwrite: bool = False) -> list[str]:
	"""Fill the candidate's profile from resume text. Empty fields only, unless overwrite is set.
	Name and email are never changed: the candidate already has them. Returns the fields filled."""
	profile = parse_resume(raw_text)
	doc = frappe.get_doc("Candidate", candidate)
	filled = []
	for field in PROFILE_FIELDS:
		value = profile.get(field)
		if field == "phone" and value and not validate_phone_number(value):
			continue  # Frappe would refuse to save it; the recruiter can type it in
		if value and (overwrite or not doc.get(field)):
			doc.set(field, value)
			filled.append(field)
	if filled:
		doc.flags.ignore_permissions = True
		doc.save()
	return filled


@frappe.whitelist()
def autofill_from_resume(candidate: str, overwrite: int | str = 0) -> list[str]:
	"""Read the candidate's resume again and fill the profile. Returns the fields filled."""
	from hrms.ats.resume import extract_raw_text, get_resume_file

	frappe.has_permission("Candidate", "write", candidate, throw=True)
	file = get_resume_file(frappe.db.get_value("Candidate", candidate, "resume"))
	if not file:
		frappe.throw(_("This candidate has no resume to read."))
	raw = extract_raw_text(file.get_content(), file.file_name)
	if not raw:
		frappe.throw(_("The resume could not be read. PDF, Word (.docx) and text files are supported."))
	return fill_profile_from_text(candidate, raw, overwrite=bool(int(overwrite)))


# ---- the Job Applicant form

# Job Applicant field -> Candidate field. The candidate is the one record of a person's profile.
APPLICANT_TO_CANDIDATE = {
	"phone_number": "phone",
	"candidate_title": "current_title",
	"candidate_employer": "current_employer",
	"skills": "skills",
	"education": "education",
	"work_experience": "work_history",
}


@frappe.whitelist()
def read_resume(file_url: str) -> dict:
	"""What can be read from an uploaded resume, as Job Applicant fields, for the form to fill in.
	Nothing is saved: the recruiter checks the values first."""
	from hrms.ats.resume import extract_raw_text

	name = frappe.db.get_value("File", {"file_url": file_url}, "name")
	if not name:
		frappe.throw(_("The resume file was not found."))
	file = frappe.get_doc("File", name)
	file.check_permission("read")
	raw = extract_raw_text(file.get_content(), file.file_name)
	if not raw:
		frappe.throw(_("The resume could not be read. PDF, Word (.docx) and text files are supported."))

	profile = parse_resume(raw)
	if profile.get("phone") and not validate_phone_number(profile["phone"]):
		profile.pop("phone")
	values = {
		"applicant_name": profile.get("full_name"),
		"email_id": profile.get("email"),
		"phone_number": profile.get("phone"),
		"candidate_title": profile.get("current_title"),
		"candidate_employer": profile.get("current_employer"),
		"skills": profile.get("skills"),
		"education": profile.get("education"),
		"work_experience": profile.get("work_history"),
	}
	return {field: value for field, value in values.items() if value}


def push_profile_to_candidate(doc, method=None):
	"""Job Applicant on_update: what the recruiter typed or auto-filled on the applicant goes to the
	candidate (the one record of the profile), and from there to the candidate's other applications."""
	if not doc.get("candidate"):
		return
	before = doc.get_doc_before_save()
	changes = {}
	for applicant_field, candidate_field in APPLICANT_TO_CANDIDATE.items():
		value = doc.get(applicant_field)
		if value and value != (before.get(applicant_field) if before else None):
			if applicant_field == "phone_number" and not validate_phone_number(value):
				continue
			changes[candidate_field] = value
	if changes:
		frappe.db.set_value("Candidate", doc.candidate, changes)
		from hrms.ats.candidates import copy_profile_to_applicants

		copy_profile_to_applicants(doc.candidate)


# ---- standard-format resume (PDF)

RESUME_HTML = """
<div style="font-family: Arial, Helvetica, sans-serif; color:#222; font-size:12px; line-height:1.5">
  <h1 style="margin:0; font-size:24px">{name}</h1>
  {headline}
  <div style="color:#555; margin-top:2px">{contact}</div>
  <hr style="border:0; border-top:1px solid #bbb; margin:12px 0">
  {sections}
</div>
"""


def section_html(title: str, body: str | None) -> str:
	if not body:
		return ""
	paragraphs = "<br>".join(escape_html(line) for line in body.splitlines() if line.strip())
	return f'<h3 style="margin:14px 0 4px; font-size:13px; text-transform:uppercase; color:#333">{escape_html(title)}</h3><div>{paragraphs}</div>'


def build_resume_html(candidate) -> str:
	headline = " at ".join(part for part in (candidate.current_title, candidate.current_employer) if part)
	contact = " &nbsp;|&nbsp; ".join(escape_html(part) for part in (candidate.email, candidate.phone) if part)
	sections = (
		section_html(_("Skills"), candidate.skills)
		+ section_html(_("Work Experience"), candidate.work_history)
		+ section_html(_("Education"), candidate.education)
	)
	return RESUME_HTML.format(
		name=escape_html(candidate.full_name or candidate.name),
		headline=f'<div style="font-size:14px; color:#444">{escape_html(headline)}</div>' if headline else "",
		contact=contact,
		sections=sections or f"<p>{escape_html(_('The profile is empty. Fill it in or auto-fill it from the resume first.'))}</p>",
	)


@frappe.whitelist()
def download_resume_pdf(candidate: str):
	"""A standard-format resume (PDF) made from the candidate's profile, to share with interviewers.
	Contains no salary."""
	from frappe.utils.pdf import get_pdf

	doc = frappe.get_doc("Candidate", candidate)
	doc.check_permission("read")
	frappe.local.response.filename = f"{(doc.full_name or doc.name).replace(' ', '_')}_Resume.pdf"
	frappe.local.response.filecontent = get_pdf(build_resume_html(doc))
	frappe.local.response.type = "pdf"
