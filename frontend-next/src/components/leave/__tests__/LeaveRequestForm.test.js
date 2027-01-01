import { mount, flushPromises } from "@vue/test-utils"
import { describe, it, expect, vi, beforeEach } from "vitest"

vi.mock("@/data/call", () => ({ call: vi.fn() }))
import { call } from "@/data/call"
vi.mock("@/data/files", () => ({ attachFileToDoc: vi.fn(() => Promise.resolve({ name: "FILE-1" })) }))
import { attachFileToDoc } from "@/data/files"
import LeaveRequestForm from "@/components/leave/LeaveRequestForm.vue"

function routeCall() {
	call.mockImplementation((method) => {
		if (method === "hrms.api.get_leave_approval_details")
			return Promise.resolve({
				leave_approver: "mgr@x.com",
				leave_approver_name: "Manager Mo",
				is_mandatory: 1,
				department_approvers: [
					{ name: "mgr@x.com", full_name: "Manager Mo" },
					{ name: "hr@x.com", full_name: "HR Hana" },
				],
			})
		if (method === "frappe.client.insert") return Promise.resolve({ name: "LV-NEW" })
		return Promise.resolve(null)
	})
}

async function attachFile(w, file) {
	const input = w.find('[data-testid="leave-attachment"]')
	Object.defineProperty(input.element, "files", { value: [file], configurable: true })
	await input.trigger("change")
	await flushPromises()
}

const mountForm = (balance = 6, extraBalances = {}) =>
	mount(LeaveRequestForm, {
		props: {
			employee: "E1",
			balanceMap: { "Annual Leave": { balance_leaves: balance, allocated_leaves: 10 }, ...extraBalances },
			holidays: [],
		},
	})

beforeEach(() => {
	call.mockReset()
	attachFileToDoc.mockClear()
	routeCall()
})

async function setPick(w, testid, value) {
	w.findComponent(`[data-testid="${testid}"]`).vm.$emit("update:modelValue", value)
	await w.vm.$nextTick()
}

describe("LeaveRequestForm", () => {
	it("shows the resolved leave approver name to the employee", async () => {
		const w = mountForm()
		await flushPromises()
		expect(w.text()).toContain("Manager Mo")
	})

	it("lets the employee pick an approver from their department list", async () => {
		const w = mountForm()
		await flushPromises()
		const select = w.find('[data-testid="leave-approver"]')
		expect(select.exists()).toBe(true)
		const values = select.findAll("option").map((o) => o.element.value)
		expect(values).toContain("mgr@x.com")
		expect(values).toContain("hr@x.com")
		await select.setValue("hr@x.com")
		await flushPromises()
		expect(w.text()).toContain("HR Hana")
	})

	it("submits with the chosen approver", async () => {
		const w = mountForm(10)
		await flushPromises()
		await w.find('[data-testid="leave-approver"]').setValue("hr@x.com")
		await setPick(w, "leave-from", "2026-12-07")
		await setPick(w, "leave-to", "2026-12-08")
		await flushPromises()
		await w.find("form").trigger("submit.prevent")
		await flushPromises()
		const insert = call.mock.calls.find((c) => c[0] === "frappe.client.insert")
		expect(insert[1].doc.leave_approver).toBe("hr@x.com")
	})

	it("requires a medical document for Sick Leave over 2 days", async () => {
		const w = mountForm(10, { "Sick Leave": { balance_leaves: 10, allocated_leaves: 10 } })
		await flushPromises()
		await w.find('[data-testid="leave-type"]').setValue("Sick Leave")
		await setPick(w, "leave-from", "2026-12-07") // Mon
		await setPick(w, "leave-to", "2026-12-09") // Wed -> 3 days
		await flushPromises()
		expect(w.find('[data-testid="attachment-required"]').exists()).toBe(true)
		expect(w.find('[data-testid="leave-submit"]').attributes("disabled")).toBeDefined()
		// attaching the document clears the block
		await attachFile(w, new File(["x"], "medical.pdf", { type: "application/pdf" }))
		expect(w.find('[data-testid="leave-submit"]').attributes("disabled")).toBeUndefined()
	})

	it("uploads the attached file against the new application after insert", async () => {
		const w = mountForm(10)
		await flushPromises()
		await setPick(w, "leave-from", "2026-12-07")
		await setPick(w, "leave-to", "2026-12-08")
		await flushPromises()
		await attachFile(w, new File(["x"], "doc.pdf", { type: "application/pdf" }))
		await w.find("form").trigger("submit.prevent")
		await flushPromises()
		expect(attachFileToDoc).toHaveBeenCalledWith(expect.any(File), {
			doctype: "Leave Application",
			name: "LV-NEW",
		})
	})

	it("blocks submit when an approver is mandatory but none is available", async () => {
		call.mockImplementation((method) => {
			if (method === "hrms.api.get_leave_approval_details")
				return Promise.resolve({ leave_approver: "", leave_approver_name: "", is_mandatory: 1, department_approvers: [] })
			if (method === "frappe.client.insert") return Promise.resolve({ name: "LV-NEW" })
			return Promise.resolve(null)
		})
		const w = mountForm(10)
		await flushPromises()
		await setPick(w, "leave-from", "2026-12-07")
		await setPick(w, "leave-to", "2026-12-08")
		await flushPromises()
		expect(w.find('[data-testid="leave-submit"]').attributes("disabled")).toBeDefined()
	})

	it("still finalizes (no duplicate) when the attachment upload fails", async () => {
		attachFileToDoc.mockRejectedValueOnce(new Error("mime rejected"))
		const w = mountForm(10)
		await flushPromises()
		await setPick(w, "leave-from", "2026-12-07")
		await setPick(w, "leave-to", "2026-12-08")
		await flushPromises()
		await attachFile(w, new File(["x"], "doc.pdf", { type: "application/pdf" }))
		await w.find("form").trigger("submit.prevent")
		await flushPromises()
		const inserts = call.mock.calls.filter((c) => c[0] === "frappe.client.insert")
		expect(inserts).toHaveLength(1)
		expect(w.emitted("submitted")).toBeTruthy()
	})

	it("blocks submit when the request exceeds the balance", async () => {
		const w = mountForm(1)
		await flushPromises()
		await setPick(w, "leave-from", "2026-12-07") // Mon
		await setPick(w, "leave-to", "2026-12-11") // Fri -> 5 working days
		await flushPromises()
		expect(w.find('[data-testid="leave-submit"]').attributes("disabled")).toBeDefined()
	})

	it("omits leave types the employee isn't eligible for from the dropdown", async () => {
		// Hajj is allocated but gated (applicable_after) -> eligible:false. The card
		// shows it (locked) on the Leaves page, but you can't request it, so it must
		// not appear in the apply dropdown. Eligible Annual (no flag) stays.
		const w = mountForm(10, { "Hajj Leave": { balance_leaves: 10, allocated_leaves: 10, eligible: false, eligible_from: "2027-08-07" } })
		await flushPromises()
		const values = w.find('[data-testid="leave-type"]').findAll("option").map((o) => o.element.value)
		expect(values).toContain("Annual Leave")
		expect(values).not.toContain("Hajj Leave")
	})

	it("submits a Leave Application with the approver and no half_day_date when half day is off", async () => {
		const w = mountForm(10)
		await flushPromises()
		await setPick(w, "leave-from", "2026-12-07")
		await setPick(w, "leave-to", "2026-12-08")
		await flushPromises()
		await w.find("form").trigger("submit.prevent")
		await flushPromises()
		const insert = call.mock.calls.find((c) => c[0] === "frappe.client.insert")
		expect(insert).toBeTruthy()
		const doc = insert[1].doc
		expect(doc.doctype).toBe("Leave Application")
		expect(doc.employee).toBe("E1")
		expect(doc.leave_type).toBe("Annual Leave")
		expect(doc.from_date).toBe("2026-12-07")
		expect(doc.to_date).toBe("2026-12-08")
		expect(doc.leave_approver).toBe("mgr@x.com")
		expect(doc.half_day_date).toBeFalsy()
	})
})
