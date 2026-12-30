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

	def test_a_cv_with_a_selected_project_section(self):
		text = (
			"ETHAN BROOKS\nSENIOR QA AUTOMATION ENGINEER\nIslamabad, Pakistan | ethan.brooks@example.com | +92 300 000 0602\n"
			"PROFESSIONAL SUMMARY\nSenior QA Automation Engineer with 7 years of experience.\n"
			"TECHNICAL SKILLS\nSelenium WebDriver • Java / TestNG • REST Assured • Postman • Jenkins • Git\n"
			"PROFESSIONAL EXPERIENCE\nSenior QA Automation Engineer | ApexWare (Fictional) | 2022–Present\n■ Designed a framework.\n"
			"■\nIntegrated suites into Jenkins.\n"
			"EDUCATION\nBS Software Engineering | Central Institute (Fictional) | 2015–2019\n"
			"SELECTED PROJECT\nClaims Processing Platform — Automated policy search.\n"
			"Experience: 7 years | Availability: 2–4 weeks | Full-time\nSAMPLE CV — ALL CANDIDATE DETAILS ARE FICTIONAL\n"
		)
		profile = parse_resume(text)
		self.assertEqual(profile["education"], "BS Software Engineering | Central Institute (Fictional) | 2015–2019")
		self.assertEqual(profile["skills"], "Selenium WebDriver, Java / TestNG, REST Assured, Postman, Jenkins, Git")
		self.assertEqual((profile["current_title"], profile["current_employer"]), ("Senior QA Automation Engineer", "ApexWare (Fictional)"))

	def test_an_unknown_heading_ends_education_whatever_its_style(self):
		edu = "BS Software Engineering | Central Institute | 2015-2019"
		underneath = "Built a claims platform, with search and reports."
		for heading in (
			"SELECTED PROJECT", "PERSONAL PROJECTS", "VOLUNTEER WORK", "HOBBIES",
			"Selected Project", "Personal Projects", "Volunteer Work", "Open Source Contributions",
			"Declaration:", "2. Declaration", "# Hobbies", "--- EXTRACURRICULAR ACTIVITIES ---", "hobbies",
		):
			with self.subTest(heading=heading):
				text = f"ETHAN BROOKS\nEDUCATION\n{edu}\n{heading}\n{underneath}\n"
				self.assertEqual(parse_resume(text)["education"], edu)

	def test_education_lines_are_not_taken_for_headings(self):
		layouts = {
			"degree on three lines": ["Bachelor of Science in Computer Science", "University of Punjab", "2015 – 2019", "CGPA: 3.5"],
			"capitals": ["MASTERS IN COMPUTER SCIENCE", "NATIONAL UNIVERSITY", "BS SOFTWARE ENGINEERING", "2015-2019"],
			"subject above school": ["Computer Science", "Example University | 2017-2021"],
			"subject above years": ["Software Engineering", "2015–2019"],
			"degree, subject, acronym": ["Master of Science", "Software Engineering", "FAST", "2020"],
			"acronym school": ["BS Software Engineering", "NUST", "2015–2019"],
			"honours": ["BS Computer Science | Example University | 2017-2021", "First Class Honours", "Deans List"],
			"capitals subject": ["MASTERS", "COMPUTER SCIENCE", "UET LAHORE", "2018"],
			"numbered": ["1. BS Computer Science, Example University, 2017-2021", "2. Intermediate, Example College, 2015"],
			"bulleted": ["• BS Computer Science — Example University (2017–2021)", "• Intermediate — Example College (2015)"],
		}
		for name, lines in layouts.items():
			with self.subTest(layout=name):
				text = "ETHAN BROOKS\nEDUCATION\n" + "\n".join(lines) + "\nSELECTED PROJECT\nBuilt a claims platform, with search.\n"
				education = parse_resume(text)["education"]
				self.assertNotIn("claims platform", education)
				for line in lines:
					self.assertIn(line.strip("• "), education)

	def test_headings_written_in_other_styles_are_found(self):
		for heading in ("Education & Training", "I. EDUCATION", "II. Education", "1) Education", "Academic Qualifications", "EDUCATION:", "# Education"):
			with self.subTest(heading=heading):
				self.assertIn("BS Software", parse_resume(f"A B\n{heading}\nBS Software Engineering | X | 2015\n").get("education", ""))
		for heading in ("Skills & Tools", "Technical Proficiency", "Technologies", "Areas of Expertise", "3. TECHNICAL SKILLS"):
			with self.subTest(heading=heading):
				self.assertIn("Selenium", parse_resume(f"A B\n{heading}\nSelenium, Java\n").get("skills", ""))

	def test_skills_in_many_list_styles(self):
		styles = {
			"squares": "Selenium ■ Java ■ Postman ■ Git", "small squares": "Selenium ▪ Java ▪ Postman ▪ Git",
			"ticks": "✓ Selenium\n✓ Java\n✓ Postman\n✓ Git", "arrows": "➢ Selenium\n➢ Java\n➢ Postman\n➢ Git",
			"numbered dot": "1. Selenium\n2. Java\n3. Postman\n4. Git", "numbered bracket": "1) Selenium\n2) Java\n3) Postman\n4) Git",
			"labels": "Testing: Selenium, Java\nTools: Postman, Git", "inline label": "Skills: Selenium, Java, Postman, Git",
			"tabs": "Selenium\tJava\tPostman\tGit", "dashes": "- Selenium\n- Java\n- Postman\n- Git", "one per line": "Selenium\nJava\nPostman\nGit",
		}
		for name, block in styles.items():
			with self.subTest(style=name):
				self.assertEqual(parse_resume(f"A B\nSKILLS\n{block}\n")["skills"], "Selenium, Java, Postman, Git")

	def test_a_wrapped_skills_line_is_joined_but_a_new_bullet_is_not(self):
		wrapped = "Manual Testing • Test Case Design • Smoke & Sanity Testing • Regression Testing • Exploratory Testing • Jira • Postman\nBasics • SQL Basics"
		self.assertIn("Postman Basics", parse_resume(f"A B\nSKILLS\n{wrapped}\n")["skills"].split(", "))
		carried = wrapped.replace("Postman\nBasics", "Postman\n• Basics")
		self.assertIn("Basics", parse_resume(f"A B\nSKILLS\n{carried}\n")["skills"].split(", "))

	def test_non_breaking_spaces_from_a_pdf_are_read_as_spaces(self):
		text = "A B\nEDUCATION\nBS Software Engineering | X | 2015\nSKILLS\nSelenium • Java\n"
		profile = parse_resume(text)
		self.assertEqual(profile["education"], "BS Software Engineering | X | 2015")
		self.assertEqual(profile["skills"], "Selenium, Java")

	def test_last_job_in_many_layouts(self):
		layouts = {
			"bars": "Senior QA Engineer | ApexWare | 2022–Present", "at": "Senior QA Engineer at ApexWare (2022 - Present)",
			"commas": "Senior QA Engineer, ApexWare, 2022-Present", "dashes": "Senior QA Engineer - ApexWare - Jan 2022 – Present",
			"title then company": "Senior QA Engineer\nApexWare | 2022–Present", "company, title, dates": "ApexWare\nSenior QA Engineer\n2022–Present",
			"title, dates, company": "Senior QA Engineer\n2022–Present\nApexWare", "bullet": "• Senior QA Engineer | ApexWare | 2022–Present",
			"dates first": "2022–Present | Senior QA Engineer | ApexWare", "company first": "ApexWare | Senior QA Engineer | 2022–Present",
			"numbered": "1. Senior QA Engineer | ApexWare | 2022–Present", "brackets": "Senior QA Engineer (ApexWare) 2022–Present",
		}
		for name, head in layouts.items():
			with self.subTest(layout=name):
				text = f"A B\nWORK EXPERIENCE\n{head}\n■ Built tests.\nQA Engineer | OldCo | 2019–2022\n"
				profile = parse_resume(text)
				self.assertEqual((profile.get("current_title"), profile.get("current_employer")), ("Senior QA Engineer", "ApexWare"))

	def test_capitals_in_work_history_are_left_alone(self):
		text = "A B\nWORK EXPERIENCE\nQA Engineer | 2020-2023\nAPEXWARE\nWrote tests.\nEDUCATION\nBS Software Engineering | X | 2015\n"
		self.assertIn("APEXWARE", parse_resume(text)["work_history"])

	def test_grouped_skills_and_tools_headings_all_end_up_in_skills(self):
		groups = (
			"Frontend Development\nReact.js, React Native, JavaScript (ES6+), TypeScript, Redux, Responsive Design\n"
			"Cloud & DevOps\nGoogle Cloud Platform (GCP), AWS (EC2, S3, RDS), Docker, CI/CD (GitHub Actions, Jenkins)\n"
			"Development Tools & Methodologies\nGit/GitHub, Agile/Scrum, TDD, Jira, Figma, Postman\n"
			"AI & Productivity Tools\nGitHub Copilot, Claude AI, ChatGPT/GPT-4, AI Code Generation & Optimization\n"
		)
		expected = [
			"React.js", "React Native", "JavaScript (ES6+)", "Redux", "Responsive Design", "Google Cloud Platform (GCP)",
			"AWS (EC2, S3, RDS)", "Docker", "CI/CD (GitHub Actions, Jenkins)", "Git/GitHub", "Agile/Scrum", "Jira",
			"GitHub Copilot", "Claude AI", "ChatGPT/GPT-4", "AI Code Generation & Optimization",
		]
		for heading in ("CORE TECHNICAL SKILLS", "TOOLS & TECHNOLOGIES", "Tools and Technologies", "TOOLS", "AI AGENTS PRODUCTIVITY TOOLS"):
			with self.subTest(heading=heading):
				text = f"JANE DOE\njane@example.com\n{heading}\n{groups}PROFESSIONAL EXPERIENCE\nFull-Stack Developer | Acme | 2020–Present\n"
				skills = parse_resume(text)["skills"]
				for item in expected:
					self.assertIn(item, skills)
				for label in ("Frontend Development", "Cloud & DevOps", "Development Tools & Methodologies", "AI & Productivity Tools"):
					self.assertNotIn(label, skills)

	def test_a_skills_section_and_a_tools_section_are_both_kept(self):
		text = "A B\nCORE SKILLS\nPython, Django\nTOOLS & TECHNOLOGIES\nDocker, Jira\nEDUCATION\nBS Software Engineering | X | 2015\n"
		profile = parse_resume(text)
		self.assertEqual(profile["skills"], "Python, Django, Docker, Jira")
		self.assertEqual(profile["education"], "BS Software Engineering | X | 2015")

	def test_html_is_escaped(self):
		import frappe

		html = build_resume_html(frappe._dict(full_name="<b>X</b>", name="C", skills="<script>1</script>"))
		self.assertNotIn("<script>", html)
		self.assertNotIn("<b>X</b>", html)
