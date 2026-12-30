// Single-document lifecycle over the same whitelisted endpoints the old /hrms
// FormView uses: load, permissions, field save, submit, cancel, draft-withdraw.
import { call } from "@/data/call"

export function getDoc(doctype, name) {
	return call("frappe.client.get", { doctype, name })
}

// frappe.client.get_doc_permissions(doctype, docname) -> { permissions: {ptype: bool} }
// in this Frappe (verified on dev). Older/other builds used `has_permission`; accept
// either. Return the flat permission map (read/write/submit/cancel/delete/...).
export async function getDocPermissions(doctype, name) {
	const res = await call("frappe.client.get_doc_permissions", { doctype, docname: name })
	return (res && (res.permissions || res.has_permission)) || {}
}

// One set_value call carrying the whole {fieldname: value} change map.
export function saveDoc(doctype, name, changes) {
	return call("frappe.client.set_value", { doctype, name, fieldname: changes })
}

export function submitDoc(doc) {
	return call("frappe.client.submit", { doc })
}

export function cancelDoc(doctype, name) {
	return call("frappe.client.cancel", { doctype, name })
}

// Withdraw a not-yet-approved draft: status -> Cancelled, docstatus stays 0,
// no ledger entry. `status` is a permlevel-1 field (only HR/approvers may write
// it), so a plain set_value from the owner is silently dropped. Go through a
// whitelisted self-service method that verifies ownership + draft state and
// cancels it with elevated permission (it can only ever set Cancelled).
export function withdrawDraft(doctype, name) {
	return call("hrms.api.withdraw_draft_request", { doctype, name })
}
