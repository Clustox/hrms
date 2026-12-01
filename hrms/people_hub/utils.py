import frappe

ATTACH_FIELDTYPES = ("Attach", "Attach Image")


def make_attached_files_private(doc, method=None):
	"""Force any file attached to a People Hub Attach/Attach Image field to be
	private, so policy PDFs, contact photos, culture photos and the banner image
	are never world-readable by URL.

	Runs on_update (the document has a name by then). Flips the File to private
	-- which moves it under /private/files and rewrites its file_url -- and
	points the field at the new URL. A field whose value is already private, or
	has no backing File record, is left alone.
	"""
	for df in doc.meta.get("fields", {"fieldtype": ["in", ATTACH_FIELDTYPES]}):
		url = doc.get(df.fieldname)
		if not url or "/private/" in url:
			continue
		file_name = frappe.db.get_value("File", {"file_url": url}, "name")
		if not file_name:
			continue
		file_doc = frappe.get_doc("File", file_name)
		if file_doc.is_private:
			continue
		file_doc.is_private = 1
		file_doc.save(ignore_permissions=True)
		if file_doc.file_url and file_doc.file_url != url:
			doc.db_set(df.fieldname, file_doc.file_url, update_modified=False)
