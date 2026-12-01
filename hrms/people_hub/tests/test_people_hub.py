import frappe
from frappe.tests.utils import FrappeTestCase

CONTENT_DOCTYPES = ["People Hub Policy", "People Hub Process", "People Hub Contact", "People Hub Photo"]
ALL_DOCTYPES = ["People Hub Settings", *CONTENT_DOCTYPES, "People Hub Process Link"]


class TestPeopleHubModel(FrappeTestCase):
	def test_all_doctypes_exist(self):
		for dt in ALL_DOCTYPES:
			self.assertTrue(frappe.db.exists("DocType", dt), dt)

	def test_employee_and_ess_have_read_each_content_doctype(self):
		for dt in CONTENT_DOCTYPES:
			for role in ["Employee", "Employee Self Service"]:
				perms = frappe.get_all("DocPerm",
					filters={"parent": dt, "role": role, "permlevel": 0}, fields=["read"])
				self.assertTrue(perms and perms[0].read, f"{role} read on {dt}")

	def test_only_hr_can_write_policy(self):
		for role, can in [("HR Manager", 1), ("HR User", 1), ("Employee", 0)]:
			perms = frappe.get_all("DocPerm",
				filters={"parent": "People Hub Policy", "role": role, "permlevel": 0},
				fields=["write"])
			got = perms[0].write if perms else 0
			self.assertEqual(int(got or 0), can, f"{role} write on Policy")


def _seed_hub():
	"""Create one published + one unpublished of each content type + settings."""
	for dt in CONTENT_DOCTYPES:
		frappe.db.delete(dt)
	frappe.db.delete("People Hub Process Link")
	s = frappe.get_single("People Hub Settings")
	s.tagline, s.subtitle = "Welcome", "Your HR home"
	s.save(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Policy", "title": "Published Policy", "category": "HR",
		"document": "/private/files/leave-policy.pdf", "published": 1, "sort_order": 1}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Policy", "title": "Draft Policy",
		"document": "/private/files/draft.pdf", "published": 0}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Process", "title": "Apply for leave", "body": "<p>Open the Leaves tab</p>",
		"published": 1, "related_links": [{"label": "Apply leave", "url": "/hrms/leaves"}]}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Process", "title": "Draft Process", "body": "<p>x</p>",
		"published": 0}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Contact", "department": "HR", "person_name": "Ayesha",
		"role": "HR Business Partner", "email": "ayesha@clustox.com", "published": 1}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Photo", "image": "/private/files/eid.jpg", "event": "Eid 2026",
		"published": 1}).insert(ignore_permissions=True)


class TestPolicyValidation(FrappeTestCase):
	def test_policy_rejects_non_pdf(self):
		doc = frappe.get_doc({"doctype": "People Hub Policy", "title": "Not a PDF",
			"document": "/private/files/notes.txt"})
		self.assertRaises(frappe.ValidationError, doc.insert)

	def test_policy_accepts_pdf(self):
		doc = frappe.get_doc({"doctype": "People Hub Policy", "title": "Leave Policy",
			"document": "/private/files/leave-policy.pdf"})
		doc.insert(ignore_permissions=True)
		self.assertTrue(doc.name)

	def test_policy_pdf_check_is_case_insensitive(self):
		doc = frappe.get_doc({"doctype": "People Hub Policy", "title": "Caps",
			"document": "/private/files/HANDBOOK.PDF"})
		doc.insert(ignore_permissions=True)
		self.assertTrue(doc.name)


class TestGetHub(FrappeTestCase):
	def setUp(self):
		_seed_hub()

	def test_returns_only_published_and_shapes_payload(self):
		from hrms.people_hub.api import get_hub
		hub = get_hub()
		self.assertEqual(hub["settings"]["tagline"], "Welcome")
		titles = [p["title"] for p in hub["policies"]]
		self.assertIn("Published Policy", titles)
		self.assertNotIn("Draft Policy", titles)
		process_titles = [p["title"] for p in hub["processes"]]
		self.assertIn("Apply for leave", process_titles)
		self.assertNotIn("Draft Process", process_titles)
		apply = next(p for p in hub["processes"] if p["title"] == "Apply for leave")
		self.assertEqual(apply["related_links"][0]["label"], "Apply leave")
		self.assertEqual(apply["related_links"][0]["url"], "/hrms/leaves")
		self.assertEqual(hub["contacts"][0]["person_name"], "Ayesha")
		self.assertEqual(hub["photos"][0]["event"], "Eid 2026")
		self.assertEqual(hub["policies"][0]["document"], "/private/files/leave-policy.pdf")
