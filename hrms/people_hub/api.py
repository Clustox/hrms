import frappe

POLICY_FIELDS = ["name", "title", "category", "icon", "summary", "document", "effective_date"]
PROCESS_FIELDS = ["name", "title", "category", "icon", "summary", "body"]
CONTACT_FIELDS = ["name", "department", "person_name", "role", "is_head", "email", "phone", "photo"]
PHOTO_FIELDS = ["name", "image", "caption", "event", "event_date"]
EVENT_FIELDS = ["name", "title", "event_date", "end_date", "location", "description"]


@frappe.whitelist()
def get_hub() -> dict:
	"""Return all published People Hub content for the PWA tab in one call.

	Enforces the caller's read permissions: `frappe.get_list` (unlike
	`frappe.get_all`, which ignores permissions) returns only records the user
	may read, so a user without `Employee`/`Employee Self Service` (or HR) read
	gets nothing -- no policy/process text, and no contact PII. Only
	`published = 1` records are returned. File fields carry their stored
	`/private/files/...` URL; the PWA fetches them with the session cookie, and
	Frappe still checks read permission on the attached record when serving them.
	"""
	# Gate the whole payload on read access: a user without People Hub read
	# (e.g. a non-employee account) gets nothing -- no content, no contact PII --
	# gracefully, rather than a hard PermissionError from get_list below.
	if not frappe.has_permission("People Hub Policy", "read"):
		return {"settings": {}, "policies": [], "processes": [], "contacts": [], "photos": [], "events": []}

	settings = (
		frappe.get_cached_doc("People Hub Settings")
		if frappe.has_permission("People Hub Settings", "read")
		else None
	)

	policies = frappe.get_list("People Hub Policy", filters={"published": 1},
		fields=POLICY_FIELDS, order_by="sort_order asc, title asc")
	processes = frappe.get_list("People Hub Process", filters={"published": 1},
		fields=PROCESS_FIELDS, order_by="sort_order asc, title asc")
	for proc in processes:
		# Child rows of a process the caller already passed the read check for.
		proc["related_links"] = frappe.get_all("People Hub Process Link",
			filters={"parent": proc["name"]}, fields=["label", "url"],
			order_by="idx asc", ignore_permissions=True)
	contacts = frappe.get_list("People Hub Contact", filters={"published": 1},
		fields=CONTACT_FIELDS, order_by="sort_order asc, person_name asc")
	photos = frappe.get_list("People Hub Photo", filters={"published": 1},
		fields=PHOTO_FIELDS, order_by="sort_order asc, event_date desc, name asc")
	# Only events that are today or still to come, soonest first.
	events = frappe.get_list("People Hub Event",
		filters={"published": 1, "event_date": [">=", frappe.utils.today()]},
		fields=EVENT_FIELDS, order_by="event_date asc, sort_order asc")

	return {
		"settings": {
			"tagline": settings.tagline,
			"subtitle": settings.subtitle,
			"banner_image": settings.banner_image,
		}
		if settings
		else {},
		"policies": policies,
		"processes": processes,
		"contacts": contacts,
		"photos": photos,
		"events": events,
	}
