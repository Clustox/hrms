import base64
import unittest

import frappe
from frappe.tests.utils import FrappeTestCase

CONTENT_DOCTYPES = ["People Hub Policy", "People Hub Process", "People Hub Contact", "People Hub Photo", "People Hub Event"]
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
		"icon": "Medical",
		"document": "/private/files/leave-policy.pdf", "published": 1, "sort_order": 1}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Policy", "title": "Draft Policy",
		"document": "/private/files/draft.pdf", "published": 0}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Process", "title": "Apply for leave", "body": "<p>Open the Leaves tab</p>",
		"icon": "Onboarding",
		"published": 1, "related_links": [{"label": "Apply leave", "url": "/hrms/leaves"}]}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Process", "title": "Draft Process", "body": "<p>x</p>",
		"published": 0}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Contact", "department": "HR", "person_name": "Ayesha",
		"role": "HR Business Partner", "email": "ayesha@clustox.com", "is_head": 1, "published": 1}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Photo", "image": "/private/files/eid.jpg", "event": "Eid 2026",
		"published": 1}).insert(ignore_permissions=True)
	# Events: one upcoming published, one past published, one upcoming unpublished.
	frappe.get_doc({"doctype": "People Hub Event", "title": "Upcoming Town Hall",
		"event_date": frappe.utils.add_days(frappe.utils.today(), 7), "location": "Auditorium",
		"published": 1}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Event", "title": "Past Picnic",
		"event_date": frappe.utils.add_days(frappe.utils.today(), -7), "published": 1}).insert(ignore_permissions=True)
	frappe.get_doc({"doctype": "People Hub Event", "title": "Draft Event",
		"event_date": frappe.utils.add_days(frappe.utils.today(), 10), "published": 0}).insert(ignore_permissions=True)


class TestGetHubPermissions(FrappeTestCase):
	def setUp(self):
		_seed_hub()

	def test_user_without_read_role_gets_no_content(self):
		from hrms.people_hub.api import get_hub

		email = "ph-norole@example.com"
		if not frappe.db.exists("User", email):
			frappe.get_doc({"doctype": "User", "email": email, "first_name": "NoRole",
				"send_welcome_email": 0, "user_type": "System User"}).insert(ignore_permissions=True)
		frappe.set_user(email)
		try:
			hub = get_hub()
		finally:
			frappe.set_user("Administrator")
		self.assertEqual(hub["policies"], [], "a user without read must see no policies")
		self.assertEqual(hub["contacts"], [], "a user without read must see no contacts (PII)")
		self.assertEqual(hub["processes"], [])
		self.assertEqual(hub["photos"], [])
		self.assertEqual(hub["events"], [])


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


PNG_1X1 = base64.b64decode(
	"iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


# Plain TestCase (not FrappeTestCase): this exercises a real physical file
# move (public -> private), which Frappe's File.on_rollback cannot cleanly
# reverse inside FrappeTestCase's per-test savepoint. We commit and clean up
# ourselves instead so the move stays consistent.
class TestPrivateFiles(unittest.TestCase):
	def test_public_attachment_is_forced_private(self):
		pub = frappe.get_doc({"doctype": "File", "file_name": "face.png",
			"is_private": 0, "content": PNG_1X1}).insert(ignore_permissions=True)
		frappe.db.commit()
		contact = None
		try:
			self.assertNotIn("/private/", pub.file_url)
			contact = frappe.get_doc({"doctype": "People Hub Contact", "department": "HR",
				"person_name": "Zara", "role": "Recruiter", "photo": pub.file_url}).insert(ignore_permissions=True)
			frappe.db.commit()
			pub.reload()
			self.assertTrue(pub.is_private, "attached file should be flipped to private")
			contact.reload()
			self.assertIn("/private/", contact.photo, "contact photo should point to the private URL")
		finally:
			if contact:
				frappe.delete_doc("People Hub Contact", contact.name, ignore_permissions=True, force=True)
			frappe.delete_doc("File", pub.name, ignore_permissions=True, force=True)
			frappe.db.commit()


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

	def test_returns_only_upcoming_published_events(self):
		from hrms.people_hub.api import get_hub
		hub = get_hub()
		titles = [e["title"] for e in hub["events"]]
		self.assertIn("Upcoming Town Hall", titles)
		self.assertNotIn("Past Picnic", titles, "past events must be excluded")
		self.assertNotIn("Draft Event", titles, "unpublished events must be excluded")
		self.assertEqual(hub["events"][0]["location"], "Auditorium")

	def test_payload_carries_icon_and_is_head(self):
		from hrms.people_hub.api import get_hub
		hub = get_hub()
		pol = next(p for p in hub["policies"] if p["title"] == "Published Policy")
		self.assertEqual(pol["icon"], "Medical")
		proc = next(p for p in hub["processes"] if p["title"] == "Apply for leave")
		self.assertEqual(proc["icon"], "Onboarding")
		hr = next(c for c in hub["contacts"] if c["person_name"] == "Ayesha")
		self.assertEqual(int(hr["is_head"]), 1)


class TestHubFieldConstants(FrappeTestCase):
	def test_field_constants_include_new_fields(self):
		from hrms.people_hub import api
		self.assertIn("icon", api.POLICY_FIELDS)
		self.assertIn("icon", api.PROCESS_FIELDS)
		self.assertIn("is_head", api.CONTACT_FIELDS)
