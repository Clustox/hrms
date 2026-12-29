import { mount, flushPromises } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"
import { createPinia, setActivePinia } from "pinia"
import { useSessionStore } from "@/stores/session"

vi.mock("@/data/doc", () => ({
	getDoc: vi.fn(),
	getDocPermissions: vi.fn(),
	saveDoc: vi.fn().mockResolvedValue(null),
	cancelDoc: vi.fn().mockResolvedValue(null),
	withdrawDraft: vi.fn().mockResolvedValue(null),
}))
vi.mock("@/data/call", () => ({ call: vi.fn().mockResolvedValue({ done: ["X"], failed: [] }) }))
vi.mock("@/composables/useDoctypeFields", () => ({
	useDoctypeFields: () => ({
		load: vi.fn().mockResolvedValue([
			{ fieldname: "leave_type", fieldtype: "Data", label: "Type" },
			{ fieldname: "half_day", fieldtype: "Check", label: "Half day" },
		]),
	}),
	fieldConfig: () => ({ create: null, relabel: {}, reqd: [], defaults: {}, order: [] }),
}))

import { getDoc, getDocPermissions, saveDoc, cancelDoc, withdrawDraft } from "@/data/doc"
import { call } from "@/data/call"
import { toastBus } from "@/data/toastBus"
import DocDetail from "@/components/doc/DocDetail.vue"

const toasts = []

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
	call.mockResolvedValue({ done: ["X"], failed: [] })
	toasts.length = 0
	toastBus.on((t) => toasts.push(t))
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

	it("manager + pending: Approve/Reject go through bulk_decision (not standard submit)", async () => {
		useSessionStore().employee = "MGR-1"
		const w = await render({
			doc: { doctype: "Attendance Request", name: "AR2", employee: "CT-1", docstatus: 0, status: "Open" },
			doctype: "Attendance Request",
			perms: { read: 1, write: 1, submit: 1, cancel: 0 },
		})
		expect(w.find('[data-testid="docdetail-approve"]').exists()).toBe(true)
		// an approver views read-only and acts via the buttons, never edits the form
		expect(w.find('[data-testid="docdetail-save"]').exists()).toBe(false)

		await w.find('[data-testid="docdetail-approve"]').trigger("click")
		await flushPromises()
		expect(call).toHaveBeenCalledWith("hrms.api.bulk_decision", {
			items: JSON.stringify([{ doctype: "Attendance Request", name: "AR2" }]),
			decision: "approve",
		})
		// the standard submit path must NOT be used (it requires HR submit perms)
		expect(saveDoc).not.toHaveBeenCalled()

		await w.find('[data-testid="docdetail-reject"]').trigger("click")
		await flushPromises()
		expect(call).toHaveBeenCalledWith("hrms.api.bulk_decision", {
			items: JSON.stringify([{ doctype: "Attendance Request", name: "AR2" }]),
			decision: "reject",
		})
	})

	it("surfaces a bulk_decision per-item failure as an error (no silent success)", async () => {
		useSessionStore().employee = "MGR-1"
		call.mockResolvedValueOnce({ done: [], failed: [{ name: "AR9", error: "You are not an approver for this request." }] })
		const w = await render({
			doc: { doctype: "Attendance Request", name: "AR9", employee: "CT-1", docstatus: 0, status: "Open" },
			doctype: "Attendance Request",
			perms: { read: 1, write: 1, submit: 1, cancel: 0 },
		})
		await w.find('[data-testid="docdetail-approve"]').trigger("click")
		await flushPromises()
		expect(toasts.some((t) => t.type === "error" && /not an approver/.test(t.message))).toBe(true)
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

	it("shows the requesting employee's name in the header (so an approver knows whose request it is)", async () => {
		useSessionStore().employee = "MGR-1"
		const w = await render({
			doc: { doctype: "Attendance Request", name: "AR7", employee: "CT-9", employee_name: "Maryam Rashid", docstatus: 0, status: "Open" },
			doctype: "Attendance Request",
			perms: { read: 1, write: 1, submit: 1, cancel: 0 },
		})
		const who = w.find('[data-testid="detail-employee"]')
		expect(who.exists()).toBe(true)
		expect(who.text()).toContain("Maryam Rashid")
	})

	it("omits the employee line when the doc carries no employee_name", async () => {
		const w = await render({
			doc: { doctype: "Leave Application", name: "LV9", employee: "CT-1", docstatus: 0, status: "Open" },
			perms: { read: 1, write: 1, submit: 0, cancel: 0 },
		})
		expect(w.find('[data-testid="detail-employee"]').exists()).toBe(false)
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
