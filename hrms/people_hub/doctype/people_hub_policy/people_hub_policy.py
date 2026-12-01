import frappe
from frappe import _
from frappe.model.document import Document


class PeopleHubPolicy(Document):
	def validate(self):
		if self.document and not self.document.lower().endswith(".pdf"):
			frappe.throw(_("Policy document must be a PDF."))
