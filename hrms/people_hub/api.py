import frappe

POLICY_FIELDS = ["name", "title", "category", "summary", "document", "effective_date"]
PROCESS_FIELDS = ["name", "title", "category", "summary", "body"]
CONTACT_FIELDS = ["name", "department", "person_name", "role", "email", "phone", "photo"]
PHOTO_FIELDS = ["name", "image", "caption", "event", "event_date"]


@frappe.whitelist()
def get_hub() -> dict:
	"""Return all published People Hub content for the PWA tab in one call.

	Runs under the caller's own permissions (every employee has read on the
	content doctypes), so a plain `frappe.get_all` already scopes correctly.
	Only `published = 1` records are returned. File fields carry their stored
	`/private/files/...` URL; the PWA fetches them with the session cookie.
	"""
	settings = frappe.get_cached_doc("People Hub Settings")

	policies = frappe.get_all("People Hub Policy", filters={"published": 1},
		fields=POLICY_FIELDS, order_by="sort_order asc, title asc")
	processes = frappe.get_all("People Hub Process", filters={"published": 1},
		fields=PROCESS_FIELDS, order_by="sort_order asc, title asc")
	for proc in processes:
		proc["related_links"] = frappe.get_all("People Hub Process Link",
			filters={"parent": proc["name"]}, fields=["label", "url"], order_by="idx asc")
	contacts = frappe.get_all("People Hub Contact", filters={"published": 1},
		fields=CONTACT_FIELDS, order_by="sort_order asc, person_name asc")
	photos = frappe.get_all("People Hub Photo", filters={"published": 1},
		fields=PHOTO_FIELDS, order_by="sort_order asc, event_date desc, name asc")

	return {
		"settings": {
			"tagline": settings.tagline,
			"subtitle": settings.subtitle,
			"banner_image": settings.banner_image,
		},
		"policies": policies,
		"processes": processes,
		"contacts": contacts,
		"photos": photos,
	}
