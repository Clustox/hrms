"""ATS: the default pipeline follows the requirements document (rejection stages, Offer Rejected, Onboarding last)."""

import frappe

from hrms.ats.backfill import upgrade_to_document_pipeline


def execute():
	count = upgrade_to_document_pipeline()
	frappe.db.commit()
	print(f"ATS pipelines upgraded to the document's stages: {count}")
