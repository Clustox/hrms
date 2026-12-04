import { mount, flushPromises } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { useSessionStore } from "@/stores/session"

vi.mock("@/data/doc", () => ({
	getDoc: vi.fn(),
	getDocPermissions: vi.fn(),
	saveDoc: vi.fn().mockResolvedValue(null),
	submitDoc: vi.fn().mockResolvedValue(null),
	cancelDoc: vi.fn().mockResolvedValue(null),
	withdrawDraft: vi.fn().mockResolvedValue(null),
}))
vi.mock("@/composables/useDoctypeFields", () => ({
	useDoctypeFields: () => ({
		load: vi.fn().mockResolvedValue([
			{ fieldname: "leave_type", fieldtype: "Data", label: "Type" },
			{ fieldname: "half_day", fieldtype: "Check", label: "Half day" },
		]),
	}),
	fieldConfig: () => ({ create: null, relabel: {}, reqd: [], defaults: {}, order: [] }),
}))

import { getDoc, getDocPermissions, saveDoc, submitDoc, cancelDoc, withdrawDraft } from "@/data/doc"
import DocDetail from "@/components/doc/DocDetail.vue"

async function render({ doc, perms, doctype = "Leave Application" }) {
	getDoc.mockResolvedValue(doc)
	getDocPermissions.mockResolvedValue(perms)
	const w = mount(DocDetail, { props: { doctype, name: doc.name } })
	await flushPromises()
	return w
}

beforeEach(() => {
	setActivePinia(createPinia())
	useSessionStore().employee = "CT-1"
	vi.clearAllMocks()
})

describe("DocDetail", () => {
	it("owner + pending draft: Save + Withdraw, no Approve/Reject/Submit", async () => {
		const w = await render({
			doc: { doctype: "Leave Application", name: "LV1", employee: "CT-1", docstatus: 0, status: "Open" },
			perms: { read: 1, write: 1, submit: 0, cancel: 0 },
		})
		expect(w.find('[data-testid="docdetail-save"]').exists()).toBe(true)
		expect(w.find('[data-testid="docdetail-withdraw"]').exists()).toBe(true)
		expect(w.find('[data-testid="docdetail-approve"]').exists()).toBe(false)
		expect(w.find('[data-testid="docdetail-reject"]').exists()).toBe(false)
	})

	it("manager + pending: Approve submits, Reject sets status only", async () => {
		useSessionStore().employee = "MGR-1"
		const w = await render({
			doc: { doctype: "Leave Application", name: "LV2", employee: "CT-1", docstatus: 0, status: "Open" },
			perms: { read: 1, write: 1, submit: 1, cancel: 0 },
		})
		expect(w.find('[data-testid="docdetail-approve"]').exists()).toBe(true)
		// an approver views read-only and acts via the buttons, never edits the form
		expect(w.find('[data-testid="docdetail-save"]').exists()).toBe(false)

		await w.find('[data-testid="docdetail-approve"]').trigger("click")
		await flushPromises()
		expect(saveDoc).toHaveBeenCalledWith("Leave Application", "LV2", { status: "Approved" })
		expect(submitDoc).toHaveBeenCalled()

		await w.find('[data-testid="docdetail-reject"]').trigger("click")
		await flushPromises()
		expect(saveDoc).toHaveBeenCalledWith("Leave Application", "LV2", { status: "Rejected" })
	})

	it("owner edit sends coerced values (Check -> 1, not boolean true)", async () => {
		const w = await render({
			doc: { doctype: "Leave Application", name: "LV4", employee: "CT-1", docstatus: 0, status: "Open" },
			perms: { read: 1, write: 1, submit: 0, cancel: 0 },
		})
		// toggle the Half day checkbox then save (save is a form submit)
		await w.find('input[type="checkbox"]').setValue(true)
		await flushPromises()
		await w.find("form").trigger("submit.prevent")
		await flushPromises()
		expect(saveDoc).toHaveBeenCalledWith("Leave Application", "LV4", { half_day: 1 })
	})

	it("Expense Claim detail is view-only: no Withdraw/Save/Approve (not status-lifecycle)", async () => {
		const w = await render({
			doctype: "Expense Claim",
			doc: { doctype: "Expense Claim", name: "EXP1", employee: "CT-1", docstatus: 0, approval_status: "Draft" },
			perms: { read: 1, write: 1, submit: 1, cancel: 0 },
		})
		expect(w.find('[data-testid="docdetail-withdraw"]').exists()).toBe(false)
		expect(w.find('[data-testid="docdetail-save"]').exists()).toBe(false)
		expect(w.find('[data-testid="docdetail-approve"]').exists()).toBe(false)
	})

	it("approved doc (docstatus 1): read-only, Cancel only with cancel perm", async () => {
		const w = await render({
			doc: { doctype: "Leave Application", name: "LV3", employee: "CT-1", docstatus: 1, status: "Approved" },
			perms: { read: 1, write: 0, submit: 0, cancel: 1 },
		})
		expect(w.find('[data-testid="docdetail-save"]').exists()).toBe(false)
		expect(w.find('[data-testid="docdetail-withdraw"]').exists()).toBe(false)
		expect(w.find('[data-testid="docdetail-cancel"]').exists()).toBe(true)
	})
})
