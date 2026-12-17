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
	"education": ("education", "academic background", "academics", "qualifications", "education and training", "academic qualifications"),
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
		"technical proficiency",
		"technologies",
		"tools",
		"tools and technologies",
		"tools and frameworks",
		"development tools",
		"tools and methodologies",
		"ai agents productivity tools",
		"areas of expertise",
		"technical expertise",
	),
	"other": (
		"summary",
		"profile",
		"professional summary",
		"objective",
		"projects",
		"certifications",
		"professional certifications",
		"certificates",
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
HEADING_LOOKUP = {name: section for section, names in HEADINGS.items() for name in names}
EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
# PDF text often puts a space around the @ ("name @gmail.com"); accept it and close it up
LOOSE_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+[ 	]*@[ 	]*[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(\+?\d[\d\s().\-]{7,}\d)")
BULLETS = "•●▪■□◦‣⁃*-–—·✓✔➢➤►▶→"
MAX_SECTION_CHARS = 3000
MAX_SKILLS = 60


EDUCATION_WORDS = re.compile(
	r"\b(bs|bsc|ba|be|bba|bca|ms|msc|ma|mba|mca|mphil|phd|bachelor|bachelors|master|masters|diploma|degree|matric|intermediate|"
	r"fsc|hssc|ssc|university|college|institute|school|academy)\b",
	re.IGNORECASE,
)
SUBJECT_WORDS = re.compile(
	r"\b(science|sciences|engineering|technology|arts|commerce|business|administration|management|computing|computer|studies|"
	r"medicine|law|accounting|finance|economics|mathematics|physics|chemistry|biology|software|electrical|mechanical|civil|"
	r"honours|honors|gpa|cgpa|grade|distinction|first class|dean)\b",
	re.IGNORECASE,
)
YEAR_FIRST = re.compile(r"^\W*(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?(?:19|20)\d{2}\b", re.IGNORECASE)
NUMBERING = re.compile(r"^\s*(?:[#>*\-=~_\s]*)(?:\(?(?:\d{1,2}|[ivxIVX]{1,4}|[A-Za-z])[.)]\s+)?")


def heading_key(line: str) -> str:
	"""The words of a heading with the decoration taken off: "II. Skills & Tools:" -> "skills and tools"."""
	text = NUMBERING.sub("", line.replace("&", " and "))
	return " ".join(re.sub(r"[^a-z ]", "", text.lower()).split())


def heading_of(line: str) -> str | None:
	key = heading_key(line)
	if 0 < len(line) <= 40 and key in HEADING_LOOKUP:
		return HEADING_LOOKUP[key]
	return None


SMALL_WORDS = {"and", "of", "the", "for", "in", "to", "&"}


def starts_new_section(line: str, following: str = "") -> bool:
	"""While reading Education: a short line on its own that looks like a heading we do not know
	("SELECTED PROJECT", "Personal Projects", "Hobbies:", "2. Declaration") and is not a degree or a school.

	The line underneath must not look like education (a degree, school or year), so "Computer Science" above
	"Example University | 2017" and a university acronym above its years both stay in Education."""
	decorated = bool(re.match(r"^\s*(?:[#>*\-=~_]+|\(?(?:\d{1,2}|[ivxIVX]{1,4}|[A-Za-z])[.)])\s+", line)) or line.rstrip().endswith(":")
	text = NUMBERING.sub("", line).strip().rstrip(":").strip(" -=~_*#")
	words = text.split()
	if not 3 <= len(text) <= 40 or not 1 <= len(words) <= 4:
		return False
	if any(char in text for char in "|,.;()@/") or any(char.isdigit() for char in text):
		return False
	if EDUCATION_WORDS.search(text) or SUBJECT_WORDS.search(text):
		return False
	# a lone short word in capitals is more likely a university (NUST, FAST, LUMS) than a heading
	if len(words) == 1 and len(text) <= 5 and not decorated:
		return False
	following_is_education = bool(
		EDUCATION_WORDS.search(following)
		or YEAR_FIRST.match(following)
		or re.search(r"\b(?:c?gpa|percentage|marks)\b", following, re.IGNORECASE)
	)
	if text.isupper():
		return not following_is_education
	# Title Case, colon, numbered or lowercase: also needs a sentence underneath, not another short line (which
	# would be the next heading, or one more education line such as "Dean's List")
	sentence = len(following.split()) >= 5 or any(char in following for char in ".,;:|—–")
	title_case = all(word[0].isupper() or word.lower() in SMALL_WORDS for word in words)
	if title_case or decorated:
		return sentence and not following_is_education
	return sentence and len(words) <= 3 and not following_is_education


def split_sections(lines: list[str]) -> tuple[list[str], dict[str, list[str]]]:
	"""The lines before the first heading, and the lines under each heading."""
	top: list[str] = []
	sections: dict[str, list[str]] = {}
	current = None
	for index, line in enumerate(lines):
		section = heading_of(line)
		# a heading we do not know (SELECTED PROJECT) must not run on into Education
		if not section and current == "education" and starts_new_section(line, lines[index + 1] if index + 1 < len(lines) else ""):
			section = "other"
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


SKILL_SEPARATORS = ",;|•●·▪■◦‣⁃➢➤►▶✓✔	"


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


SKILL_LABEL = re.compile(r"^[A-Za-z][A-Za-z &/]{0,30}:\s+(?=\S)")
LIST_NUMBER = re.compile(r"^\(?\d{1,2}[.)]\s+")
WRAPPED_AT = 90  # a skills line this long that does not end in a separator carries on in the next line


def join_wrapped(lines: list[str]) -> list[str]:
	"""PDF text wraps a long list in the middle of an item ("... Postman" / "Basics • SQL"): glue them back."""
	joined: list[str] = []
	for line in lines:
		text = clean(line)
		if joined:
			before = clean(joined[-1])
			listed = any(char in before for char in SKILL_SEPARATORS) and any(char in text for char in SKILL_SEPARATORS)
			if listed and len(before) >= WRAPPED_AT and before[-1] not in SKILL_SEPARATORS and line.strip()[:1] not in BULLETS + "|,;":
				joined[-1] = before + " " + text
				continue
		joined.append(line)
	return joined


def find_skills(lines: list[str]) -> str:
	skills: list[str] = []
	lines = join_wrapped([line for line in lines if clean(line)])
	for index, line in enumerate(lines):
		text = SKILL_LABEL.sub("", clean(line))
		following = clean(lines[index + 1]) if index + 1 < len(lines) else ""
		# a line with no separator that sits above a list is a group label ("Frontend Development")
		if not any(char in text for char in SKILL_SEPARATORS) and any(char in following for char in SKILL_SEPARATORS):
			continue
		for item in split_skills(text):
			item = LIST_NUMBER.sub("", clean(item)).strip(" .:")
			if item and len(item) <= 40 and item.lower() not in (s.lower() for s in skills):
				skills.append(item)
	return ", ".join(skills[:MAX_SKILLS])


def lines_text(lines: list[str]) -> str:
	return "\n".join(clean(line) for line in lines if clean(line))[:MAX_SECTION_CHARS]


DATES = re.compile(r"[\(\[]?\s*\b(?:19|20)\d{2}\b.*$|[\(\[]?\s*(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{4}.*$", re.I)


TITLE_WORDS = re.compile(
	r"\b(engineer|developer|manager|analyst|lead|architect|consultant|tester|designer|administrator|officer|specialist|"
	r"director|intern|associate|executive|coordinator|head|supervisor|programmer|technician|assistant|qa|sdet|devops)\b",
	re.IGNORECASE,
)
LEADING_DATES = re.compile(
	r"^\W*(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?(?:19|20)\d{2}\s*[–—\-to]*\s*"
	r"(?:present|current|now|(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?(?:19|20)\d{2})?\s*[|,:\-–—]?\s*",
	re.IGNORECASE,
)
JOB_SPLIT = r"\s+at\s+|\s*[,|]\s*|\s+[-–—]\s+"


def first_part(line: str) -> str:
	"""The name at the start of a line, before a date, comma, bar or dash."""
	text = DATES.sub("", LEADING_DATES.sub("", line)).strip(" ,-|–—:")
	return re.split(JOB_SPLIT, text, maxsplit=1, flags=re.I)[0].strip()


def find_last_job(lines: list[str]) -> tuple[str | None, str | None]:
	"""Job title and company of the first (most recent) entry of the work history, when it is written as
	'Title, Company (dates)', 'Title at Company', 'Title - Company', 'Title | Company', 'Title (Company) dates',
	'dates | Title | Company', with the company first, or over two or three lines."""
	entries = [LIST_NUMBER.sub("", clean(line)) for line in lines if clean(line)]
	if not entries:
		return None, None
	text = DATES.sub("", LEADING_DATES.sub("", entries[0])).strip(" ,-|–—:")
	parts = re.split(JOB_SPLIT, text, maxsplit=1, flags=re.I)
	if len(parts) == 2 and all(0 < len(part.strip()) <= 80 for part in parts):
		title = parts[0].strip()
		# the company is what comes before a location: "Company, City"
		company = re.split(r"\s*[,|]\s*", parts[1].strip())[0]
		# "Company | Title | dates": the part that reads like a job title is the title
		if TITLE_WORDS.search(company) and not TITLE_WORDS.search(title):
			title, company = company, title
		return title, company
	named = re.match(r"^(.+?)\s*\(([^)]{2,60})\)\s*$", text)
	if named and TITLE_WORDS.search(named.group(1)):
		return named.group(1).strip(), named.group(2).strip()
	if not 0 < len(text) <= 80:
		return None, None
	# title on one line, dates on the next, company on the third
	date_line = re.sub(r"[^a-z]", "", DATES.sub("", entries[1].lower()) if len(entries) > 1 else "x")
	if len(entries) >= 3 and (not date_line or date_line in ("present", "current", "now")) and len(text) <= 80:
		company = re.split(r"\s*[|,]\s*|\s+[-–—]\s+", entries[2])[0].strip()
		if 0 < len(company) <= 80:
			return text, company
	# two lines: "Title" then "Company | dates", or three: "Company", "Title", "dates"
	if len(entries) >= 2:
		second = first_part(entries[1])
		if second and len(second) <= 80:
			if TITLE_WORDS.search(text) and not TITLE_WORDS.search(second):
				return text, second
			if TITLE_WORDS.search(second) and not TITLE_WORDS.search(text):
				return second, text
	return None, None


def parse_resume(raw_text: str) -> dict:
	"""Name, email, phone, skills, education and work history found in a resume's text."""
	text = (raw_text or "").replace(" ", " ").replace(" ", " ").replace(" ", " ")
	text = text.replace("​", "").replace("﻿", "")
	lines = [line.rstrip() for line in text.splitlines()]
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


def phone_can_go_to_candidate(doc, before, phone: str) -> bool:
	"""A phone number on an application goes to the candidate only when it is valid, belongs to no other
	candidate, and either the recruiter edited an existing application or the candidate has no phone yet.
	A new application never replaces the number a candidate already has."""
	from hrms.ats.candidates import find_duplicate

	if not validate_phone_number(phone) or find_duplicate(None, phone, exclude=doc.candidate):
		return False
	return before is not None or not frappe.db.get_value("Candidate", doc.candidate, "phone")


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
			if applicant_field == "phone_number" and not phone_can_go_to_candidate(doc, before, value):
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
