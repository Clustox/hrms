import unittest

from hrms.ats.resume_profile import build_resume_html, parse_resume

SAMPLE = """AYESHA KHAN
Senior Software Engineer
ayesha.khan@example.com | +92 300 1234567 | linkedin.com/in/ayeshakhan

PROFESSIONAL SUMMARY
Engineer with eight years of experience.

WORK EXPERIENCE
Senior Software Engineer, Pixelforge Studio (2021 - Present)
- Led a team of five building a hiring platform
Software Engineer, Kernel Works (2017 - 2021)
- Built payment integrations

EDUCATION
BS Computer Science, FAST University, 2013 - 2017

SKILLS
Python, Frappe, Vue.js; PostgreSQL | Docker
"""


class TestParseResume(unittest.TestCase):
	def test_reads_contact_details(self):
		profile = parse_resume(SAMPLE)
		self.assertEqual(profile["full_name"], "Ayesha Khan")
		self.assertEqual(profile["email"], "ayesha.khan@example.com")
		self.assertEqual(profile["phone"], "+92 300 1234567")

	def test_email_with_a_space_around_the_at_sign(self):
		self.assertEqual(parse_resume("Jo Doe\njo.doe @gmail.com | +92 300 1234567")["email"], "jo.doe@gmail.com")

	def test_reads_sections_by_heading(self):
		profile = parse_resume(SAMPLE)
		self.assertIn("Pixelforge Studio", profile["work_history"])
		self.assertIn("Kernel Works", profile["work_history"])
		self.assertNotIn("FAST University", profile["work_history"])
		self.assertEqual(profile["education"], "BS Computer Science, FAST University, 2013 - 2017")
		self.assertEqual(profile["skills"], "Python, Frappe, Vue.js, PostgreSQL, Docker")

	def test_education_stops_at_the_next_known_heading(self):
		text = (
			"EDUCATION\nBSc Software Engineering, COMSATS\n"
			"PROFESSIONAL CERTIFICATIONS\nAWS Associate (2021)\n"
			"AI AGENTS & PRODUCTIVITY TOOLS\nGitHub Copilot: code completion\n"
			"ADDITIONAL INFORMATION\nLanguages: English"
		)
		self.assertEqual(parse_resume(text)["education"], "BSc Software Engineering, COMSATS")

	def test_skills_grouped_under_labels_with_brackets(self):
		text = (
			"CORE TECHNICAL SKILLS\nFrontend Development\nReact.js, JavaScript (ES6+), HTML5\n"
			"Cloud & DevOps\nAWS (EC2, S3, RDS), Docker\nPROFESSIONAL EXPERIENCE\nDev, Acme (2020 - 2022)"
		)
		self.assertEqual(parse_resume(text)["skills"], "React.js, JavaScript (ES6+), HTML5, AWS (EC2, S3, RDS), Docker")

	def test_reads_the_last_job_title_and_company(self):
		profile = parse_resume(SAMPLE)
		self.assertEqual(profile["current_title"], "Senior Software Engineer")
		self.assertEqual(profile["current_employer"], "Pixelforge Studio")

	def test_last_job_in_other_layouts(self):
		from hrms.ats.resume_profile import find_last_job

		self.assertEqual(find_last_job(["Data Analyst at Devlynk (Jan 2022 - Present)"]), ("Data Analyst", "Devlynk"))
		self.assertEqual(find_last_job(["QA Engineer - Kernel Works | 2019-2021"]), ("QA Engineer", "Kernel Works"))
		self.assertEqual(
			find_last_job(["Computer Instructor — Pakistan Railways Academy, Walton, Lahore 2022 – 2023"]),
			("Computer Instructor", "Pakistan Railways Academy"),
		)
		self.assertEqual(
			find_last_job(["Full-Stack Developer", "08/2023 – Present", "Clustox | Lahore, Pakistan", "Built apps"]),
			("Full-Stack Developer", "Clustox"),
		)
		self.assertEqual(find_last_job(["Freelance work 2020"]), (None, None))
		self.assertEqual(find_last_job([]), (None, None))

	def test_a_resume_without_headings_fills_only_what_it_can(self):
		profile = parse_resume("Some text only\nno structure at all")
		self.assertNotIn("education", profile)
		self.assertNotIn("skills", profile)

	def test_empty_text(self):
		self.assertEqual(parse_resume(""), {})

	def test_pdf_html_has_the_profile_and_no_salary(self):
		import frappe

		candidate = frappe._dict(
			full_name="Ayesha Khan",
			name="CAND-1",
			email="ayesha.khan@example.com",
			phone="+92 300 1234567",
			current_title="Engineer",
			current_employer="Pixelforge",
			skills="Python, Frappe",
			work_history="Engineer, Pixelforge",
			education="BS Computer Science",
		)
		html = build_resume_html(candidate)
		for text in ("Ayesha Khan", "Python, Frappe", "BS Computer Science", "Engineer at Pixelforge"):
			self.assertIn(text, html)
		self.assertNotIn("alary", html)

	def test_selected_project_does_not_end_up_in_education(self):
		text = (
			"ETHAN BROOKS
ethan.brooks@example.com
EDUCATION
BS Software Engineering | Central Institute | 2015-2019
"
			"SELECTED PROJECT
Claims Processing Platform - automated policy search.
"
			"Experience: 7 years | Availability: 2-4 weeks | Full-time
"
		)
		profile = parse_resume(text)
		self.assertEqual(profile["education"], "BS Software Engineering | Central Institute | 2015-2019")

	def test_any_projects_heading_stays_out_of_education(self):
		for heading in ("SELECTED PROJECT", "Personal Projects", "Major Projects:", "Freelance Projects", "Project Experience", "Open Source Projects", "HOBBIES"):
			with self.subTest(heading=heading):
				text = f"ETHAN BROOKS
EDUCATION
BS Software Engineering | 2015-2019
{heading}
Built a claims platform.
"
				self.assertEqual(parse_resume(text)["education"], "BS Software Engineering | 2015-2019")

	def test_a_project_job_title_is_not_a_heading(self):
		text = "ETHAN BROOKS
EDUCATION
BS Software Engineering | 2015-2019
Project Manager
Led a team.
"
		self.assertIn("Project Manager", parse_resume(text)["education"])

	def test_html_is_escaped(self):
		import frappe

		html = build_resume_html(frappe._dict(full_name="<b>X</b>", name="C", skills="<script>1</script>"))
		self.assertNotIn("<script>", html)
		self.assertNotIn("<b>X</b>", html)
