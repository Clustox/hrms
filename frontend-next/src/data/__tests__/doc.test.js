import { describe, it, expect, vi, beforeEach } from "vitest"

vi.mock("@/data/call", () => ({ call: vi.fn() }))
import { call } from "@/data/call"
import { getDoc, getDocPermissions, saveDoc, submitDoc, cancelDoc, withdrawDraft } from "@/data/doc"

beforeEach(() => {
	call.mockReset()
})

describe("doc lifecycle data layer", () => {
	it("getDoc loads via frappe.client.get and returns the doc", async () => {
		const doc = { name: "LV1", status: "Open" }
		call.mockResolvedValue(doc)
		const result = await getDoc("Leave Application", "LV1")
		expect(call).toHaveBeenCalledWith("frappe.client.get", { doctype: "Leave Application", name: "LV1" })
		expect(result).toBe(doc)
	})

	it("getDocPermissions returns the permission map (real key is `permissions`)", async () => {
		// This Frappe returns { permissions: {...} } (verified on dev), not has_permission.
		call.mockResolvedValue({ permissions: { read: 1, write: 1, submit: 0 } })
		const perms = await getDocPermissions("Leave Application", "LV1")
		expect(call).toHaveBeenCalledWith("frappe.client.get_doc_permissions", {
			doctype: "Leave Application",
			docname: "LV1",
		})
		expect(perms).toEqual({ read: 1, write: 1, submit: 0 })
	})

	it("getDocPermissions still tolerates a has_permission-shaped response", async () => {
		call.mockResolvedValue({ has_permission: { read: 1, write: 0 } })
		expect(await getDocPermissions("Leave Application", "LV1")).toEqual({ read: 1, write: 0 })
	})

	it("saveDoc sends one set_value with the field map", async () => {
		call.mockResolvedValue(null)
		await saveDoc("Leave Application", "LV1", { from_date: "2026-12-07" })
		expect(call).toHaveBeenCalledWith("frappe.client.set_value", {
			doctype: "Leave Application",
			name: "LV1",
			fieldname: { from_date: "2026-12-07" },
		})
	})

	it("submitDoc submits the full doc", async () => {
		const doc = { doctype: "Leave Application", name: "LV1", status: "Approved" }
		call.mockResolvedValue(null)
		await submitDoc(doc)
		expect(call).toHaveBeenCalledWith("frappe.client.submit", { doc })
	})

	it("cancelDoc cancels by doctype + name", async () => {
		call.mockResolvedValue(null)
		await cancelDoc("Leave Application", "LV1")
		expect(call).toHaveBeenCalledWith("frappe.client.cancel", { doctype: "Leave Application", name: "LV1" })
	})

	it("withdrawDraft calls the self-service withdraw endpoint", async () => {
		// status is a permlevel-1 field, so a plain set_value is silently dropped
		// for the owner; go through a whitelisted method that cancels the draft safely.
		call.mockResolvedValue("Cancelled")
		await withdrawDraft("Leave Application", "LV1")
		expect(call).toHaveBeenCalledWith("hrms.api.withdraw_draft_request", {
			doctype: "Leave Application",
			name: "LV1",
		})
	})
})
