import frappe


@frappe.whitelist()
def get_hub() -> dict:
	"""Aggregate all published People Hub content for the PWA tab.

	Implemented in Task 2. Runs under the caller's permissions, so every
	employee (who has read on the content doctypes) can call it.
	"""
	return {"settings": {}, "policies": [], "processes": [], "contacts": [], "photos": []}
