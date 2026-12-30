"""Tests for self-service withdraw of an unapproved request.

Leave Application's `status` field is permlevel-1 (only HR / approvers may write
it), so the PWA's old client.set_value(status="Cancelled") was silently dropped
for the owner and the leave stayed "Pending". withdraw_draft_request cancels the
owner's own draft with elevated permission -- but only ever to "Cancelled", and
only on a docstatus=0 doc they own.
"""

import frappe
from frappe.tests.utils import FrappeTestCase
from unittest.mock import patch, MagicMock

from hrms.api import withdraw_draft_request


def _doc(owner="nimra@x.com", docstatus=0, status="Pending"):
	d = MagicMock()
	d.owner = owner
	d.docstatus = docstatus
	d.status = status
	return d


class TestWithdrawDraftRequest(FrappeTestCase):
	def test_rejects_unsupported_doctype(self):
		with patch.object(frappe, "get_doc") as m_get:
			self.assertRaises(frappe.ValidationError, withdraw_draft_request, "Expense Claim", "EC-1")
		m_get.assert_not_called()  # bailed before loading the doc

	def test_rejects_when_not_owner(self):
		with patch.object(frappe.session, "user", "someone.else@x.com"), patch.object(
			frappe, "get_doc", return_value=_doc(owner="nimra@x.com")
		):
			self.assertRaises(frappe.PermissionError, withdraw_draft_request, "Leave Application", "LV1")

	def test_rejects_when_already_submitted(self):
		with patch.object(frappe.session, "user", "nimra@x.com"), patch.object(
			frappe, "get_doc", return_value=_doc(owner="nimra@x.com", docstatus=1, status="Approved")
		):
			self.assertRaises(frappe.ValidationError, withdraw_draft_request, "Leave Application", "LV1")

	def test_noop_when_already_cancelled(self):
		doc = _doc(owner="nimra@x.com", status="Cancelled")
		with patch.object(frappe.session, "user", "nimra@x.com"), patch.object(frappe, "get_doc", return_value=doc):
			res = withdraw_draft_request("Leave Application", "LV1")
		self.assertEqual(res, "Cancelled")
		doc.db_set.assert_not_called()  # nothing to change

	def test_owner_pending_draft_is_cancelled(self):
		doc = _doc(owner="nimra@x.com", docstatus=0, status="Pending")
		with patch.object(frappe.session, "user", "nimra@x.com"), patch.object(frappe, "get_doc", return_value=doc):
			res = withdraw_draft_request("Leave Application", "LV1")
		self.assertEqual(res, "Cancelled")
		doc.db_set.assert_called_once_with("status", "Cancelled")  # the ONLY status it can set
		doc.publish_update.assert_called_once()
